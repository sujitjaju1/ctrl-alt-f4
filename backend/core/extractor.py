import re
import logging
import pdfplumber
from .gemini_client import generate_json
from .pii_redactor import redact_pii

logger = logging.getLogger(__name__)

# Keywords that indicate a Policy Schedule (personalised document with actual numbers)
_SCHEDULE_SIGNALS = [
    "policy schedule", "policy no", "policy number", "insured name",
    "sum insured", "sum assured", "premium amount", "date of commencement",
    "risk commencement", "policy period", "proposer name"
]

# Section headings to search for in policy wording documents
_SECTION_KEYWORDS = [
    "waiting period", "pre-existing", "co-payment", "co pay", "copay",
    "room rent", "room charge", "bed charge", "icu", "intensive care",
    "restoration", "reinstatement", "no claim bonus", "cumulative bonus",
    "exclusion", "not covered", "deductible", "sum insured",
    "opd", "out-patient", "outpatient", "network hospital",
    # conditional co-pay triggers
    "non-network", "non network", "out of network", "zone", "city class",
    "ayush", "maternity", "cataract", "senior citizen", "above 60",
    "age-based", "disease specific", "policyholder shall bear",
    "insured shall bear", "patient contribution", "proportionate deduction",
]


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract raw text from a PDF file, page by page."""
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def _is_policy_schedule(text: str) -> bool:
    """Return True if the text looks like a personalised Policy Schedule."""
    lower = text[:5000].lower()
    hits = sum(1 for kw in _SCHEDULE_SIGNALS if kw in lower)
    return hits >= 3


def _extract_relevant_sections(full_text: str, max_chars: int = 12000) -> str:
    """
    Instead of blindly taking the first N chars, find paragraphs that contain
    insurance-critical keywords and stitch them together.
    This ensures waiting periods / exclusions buried deep in a wording doc are captured.
    """
    lower = full_text.lower()
    collected = []
    seen_positions = set()

    for keyword in _SECTION_KEYWORDS:
        pos = 0
        while True:
            idx = lower.find(keyword, pos)
            if idx == -1:
                break
            # Grab a 600-char window around the keyword (back 100, forward 500)
            start = max(0, idx - 100)
            end   = min(len(full_text), idx + 500)
            # Avoid overlapping windows
            bucket = start // 400
            if bucket not in seen_positions:
                seen_positions.add(bucket)
                collected.append(full_text[start:end])
            pos = idx + 1
            if len(collected) > 60:   # cap to avoid runaway
                break

    if not collected:
        return full_text[:max_chars]

    stitched = "\n---\n".join(collected)
    return stitched[:max_chars]


def analyze_policy_pdf(pdf_path: str) -> dict:
    """
    Extracts structured fields from an insurance policy PDF.
    Works for both Policy Schedule (personalised) and Policy Wording (T&C booklet).
    """
    raw_text = extract_text_from_pdf(pdf_path)

    if len(raw_text.strip()) < 100:
        raise ValueError(
            "This PDF could not be read as text. "
            "It may be a scanned image. Please upload a digital PDF."
        )

    logger.info("PDF text length: %d chars", len(raw_text))

    is_schedule = _is_policy_schedule(raw_text)
    logger.info("Document type: %s", "Policy Schedule" if is_schedule else "Policy Wording / Generic")

    # Build the text block to send to the LLM
    if is_schedule:
        # Policy Schedule: first 8k chars usually contain all personal data
        text_block = raw_text[:8000]
        doc_type_note = "This is a personalised Policy Schedule. It should contain the actual sum insured, premium, and personal details."
    else:
        # Policy Wording: smart section extraction from the full document
        text_block = _extract_relevant_sections(raw_text, max_chars=12000)
        doc_type_note = (
            "This is a Policy Wording document (terms & conditions booklet). "
            "It does NOT contain the personal sum insured or premium — those are in the Policy Schedule. "
            "Extract whatever you CAN find: waiting periods, co-payment clauses, room rent limits, exclusions, etc. "
            "Return null for sum_insured and premium_annual."
        )

    # ── PII redaction: strip personal identifiers before the text hits any LLM ─
    # Insurer names, policy financial values, and clause text are preserved.
    # Personal names, DOBs, policy numbers, phone/email are replaced with tokens.
    _redaction = redact_pii(text_block)
    text_block  = _redaction.sanitized_text
    if _redaction.redaction_count > 0:
        logger.info("[PII] Redacted %d items from PDF text before extraction.", _redaction.redaction_count)

    prompt = f"""
You are an expert at reading Indian health insurance and mediclaim documents.

DOCUMENT TYPE NOTE: {doc_type_note}

Extract the following fields from the policy text below.
RULES:
- Extract ONLY what is explicitly stated. Do NOT guess or invent values.
- If a value is not present, return null.
- Indian policies say "Sum Insured" (not "coverage limit").
- Room rent limits appear as "₹X,000 per day" or "X% of Sum Insured per day".
- Waiting periods are in months — convert if stated in years (2 years = 24 months).
- Co-payment may appear as "X% co-pay", "patient bears X%", or "co-payment of X%".
- Restoration appears as "Restore", "Reinstate", "Automatic Restoration of Sum Insured".
- NCB appears as "No Claim Bonus", "Cumulative Bonus", "Renewal Bonus".

FIELDS TO EXTRACT (return all 16 keys):
1.  policy_name        — Official plan name (string).
2.  carrier            — Insurance company name (string).
3.  sum_insured        — Total coverage in INR as integer (e.g. 500000). null if not found.
4.  premium_annual     — Annual premium in INR as integer. null if not found.
5.  room_rent_limit    — Daily room rent cap as integer INR (e.g. 5000), OR "No Limit". null if not mentioned.
6.  co_payment         — Base co-pay percentage as integer (0 if explicitly nil/waived, null if not mentioned at all).
7.  waiting_periods    — {{"pre_existing": months as integer, "specific_illness": months as integer}}. Use null for each if not found.
8.  exclusions         — Top 5 permanent exclusions as plain English list of strings. null if not found.
9.  icu_charges_limit  — ICU daily limit in INR as integer, or "No Limit". null if not mentioned.
10. restoration_benefit — true/false/null.
11. no_claim_bonus     — NCB % per claim-free year as integer (0 if no NCB). null if not mentioned.
12. deductible         — Compulsory deductible in INR as integer (0 if none). null if not mentioned.
13. network_hospitals  — Count/description of cashless hospitals (string). null if not mentioned.
14. wellness_benefits  — List of wellness/preventive benefits (list of strings, empty list if none).
15. opd_coverage       — true/false/null.
16. conditional_copay  — Conditional co-pay clauses found in the document. Return null if none found.
    Look for phrases like "co-payment shall apply", "insured shall bear", "patient contribution",
    "policyholder shall pay", "proportionate deduction", "non-network", "zone mismatch", "city class".
    Return an object with these keys (each null if not found):
    {{
      "age_based":        {{"threshold_age": integer, "copay_pct": integer}} or null,
      "non_network":      integer (co-pay % for non-network/non-empanelled hospitals) or null,
      "zone_mismatch":    integer (co-pay % when treated outside registered zone/city class) or null,
      "disease_specific": integer (co-pay % for specific listed diseases) or null,
      "ayush":            integer (co-pay % for AYUSH / alternative medicine treatment) or null,
      "maternity":        integer (co-pay % for maternity / delivery claims) or null,
      "cataract":         integer (co-pay % for cataract surgery) or null
    }}

POLICY TEXT:
{text_block}

Return ONLY valid JSON with exactly these 16 keys. No explanation, no markdown.
"""

    extracted = generate_json(prompt)

    # Log every extracted field
    logger.info("=== EXTRACTION RESULTS ===")
    logger.info("Policy: %s | Carrier: %s", extracted.get("policy_name"), extracted.get("carrier"))
    logger.info("Sum Insured: %s | Premium: %s", extracted.get("sum_insured"), extracted.get("premium_annual"))
    logger.info("Co-payment: %s%% | Room Rent: %s", extracted.get("co_payment"), extracted.get("room_rent_limit"))
    wp = (extracted.get("waiting_periods") or {})
    logger.info("Waiting pre-existing: %s months | Restoration: %s | NCB: %s%%",
                wp.get("pre_existing"), extracted.get("restoration_benefit"), extracted.get("no_claim_bonus"))
    logger.info("ICU: %s | OPD: %s | Hospitals: %s",
                extracted.get("icu_charges_limit"), extracted.get("opd_coverage"), extracted.get("network_hospitals"))
    logger.info("Exclusions: %s", extracted.get("exclusions"))
    logger.info("==========================")

    # Attach document type so the engine can surface the right warning
    extracted["_doc_type"] = "schedule" if is_schedule else "wording"
    return extracted


def merge_extractions(schedule_data: dict, wording_data: dict) -> dict:
    """
    Merge a Policy Schedule extraction with a Policy Wording extraction.

    Strategy:
    - Start with the Wording as the base (it has all clause details:
      waiting periods, room rent, restoration, NCB, exclusions, etc.)
    - Override with Schedule values wherever the Schedule has a concrete
      non-null value (it has the real financial numbers: sum insured, premium,
      co-payment confirmation, carrier name).
    - For nested dicts (waiting_periods), merge field-by-field so neither
      document's sub-fields are silently dropped.
    - Internal keys (prefixed _) are handled separately and never overwritten
      by this merge.
    """
    # Start with wording as base — rich clause detail
    merged = {k: v for k, v in wording_data.items() if not k.startswith("_")}

    for key, val in schedule_data.items():
        if key.startswith("_"):
            continue  # skip _doc_type etc — set explicitly below

        if val is None:
            continue  # Schedule doesn't have it → keep Wording's value

        existing = merged.get(key)

        if isinstance(val, dict) and isinstance(existing, dict):
            # Nested dict e.g. waiting_periods — merge at field level
            # Schedule's non-null sub-values take priority
            merged_sub = dict(existing)
            for sub_k, sub_v in val.items():
                if sub_v is not None:
                    merged_sub[sub_k] = sub_v
            merged[key] = merged_sub

        elif isinstance(val, list):
            # Lists (exclusions, wellness_benefits) — use Schedule's if non-empty
            if val:
                merged[key] = val

        else:
            # Scalar — Schedule wins when it has a value
            merged[key] = val

    merged["_doc_type"] = "combined"
    logger.info("Merged extraction: sum=%s, premium=%s, co_pay=%s, room=%s, restoration=%s, waiting=%s",
                merged.get("sum_insured"), merged.get("premium_annual"),
                merged.get("co_payment"), merged.get("room_rent_limit"),
                merged.get("restoration_benefit"), merged.get("waiting_periods"))
    return merged


def extract_policy_data(pdf_path: str) -> dict:
    return analyze_policy_pdf(pdf_path)


# ── Text extraction (for pasted policy text from websites) ───────────────────

_EXTRACTION_PROMPT_TEMPLATE = """
You are an expert at reading Indian health insurance and mediclaim documents.

DOCUMENT TYPE NOTE: {doc_type_note}

Extract the following fields from the policy text below.
RULES:
- Extract ONLY what is explicitly stated. Do NOT guess or invent values.
- If a value is not present, return null.
- Indian policies say "Sum Insured" (not "coverage limit").
- Room rent limits appear as "₹X,000 per day" or "X% of Sum Insured per day".
- Waiting periods are in months — convert if stated in years (2 years = 24 months).
- Co-payment may appear as "X% co-pay", "patient bears X%", or "co-payment of X%".
- Restoration appears as "Restore", "Reinstate", "Automatic Restoration of Sum Insured".
- NCB appears as "No Claim Bonus", "Cumulative Bonus", "Renewal Bonus".

FIELDS TO EXTRACT (return all 16 keys):
1.  policy_name        — Official plan name (string).
2.  carrier            — Insurance company name (string).
3.  sum_insured        — Total coverage in INR as integer (e.g. 500000). null if not found.
4.  premium_annual     — Annual premium in INR as integer. null if not found.
5.  room_rent_limit    — Daily room rent cap as integer INR (e.g. 5000), OR "No Limit". null if not mentioned.
6.  co_payment         — Base co-pay percentage as integer (0 if explicitly nil/waived, null if not mentioned at all).
7.  waiting_periods    — {{"pre_existing": months as integer, "specific_illness": months as integer}}. Use null for each if not found.
8.  exclusions         — Top 5 permanent exclusions as plain English list of strings. null if not found.
9.  icu_charges_limit  — ICU daily limit in INR as integer, or "No Limit". null if not mentioned.
10. restoration_benefit — true/false/null.
11. no_claim_bonus     — NCB % per claim-free year as integer (0 if no NCB). null if not mentioned.
12. deductible         — Compulsory deductible in INR as integer (0 if none). null if not mentioned.
13. network_hospitals  — Count/description of cashless hospitals (string). null if not mentioned.
14. wellness_benefits  — List of wellness/preventive benefits (list of strings, empty list if none).
15. opd_coverage       — true/false/null.
16. conditional_copay  — Conditional co-pay clauses found in the document. Return null if none found.
    Look for phrases like "co-payment shall apply", "insured shall bear", "patient contribution",
    "policyholder shall pay", "proportionate deduction", "non-network", "zone mismatch", "city class".
    Return an object with these keys (each null if not found):
    {{
      "age_based":        {{"threshold_age": integer, "copay_pct": integer}} or null,
      "non_network":      integer (co-pay % for non-network/non-empanelled hospitals) or null,
      "zone_mismatch":    integer (co-pay % when treated outside registered zone/city class) or null,
      "disease_specific": integer (co-pay % for specific listed diseases) or null,
      "ayush":            integer (co-pay % for AYUSH / alternative medicine treatment) or null,
      "maternity":        integer (co-pay % for maternity / delivery claims) or null,
      "cataract":         integer (co-pay % for cataract surgery) or null
    }}

POLICY TEXT:
{text_block}

Return ONLY valid JSON with exactly these 16 keys. No explanation, no markdown.
"""


def analyze_policy_text(raw_text: str) -> dict:
    """
    Extract structured policy fields from raw text pasted from a website or document.
    Reuses the same LLM prompt and detection logic as analyze_policy_pdf — just
    skips the PDF parsing step.
    """
    if len(raw_text.strip()) < 80:
        raise ValueError("Text is too short to contain policy information.")

    logger.info("Raw text length for text extraction: %d chars", len(raw_text))

    is_schedule = _is_policy_schedule(raw_text)
    logger.info("Text type detected: %s", "Policy Schedule" if is_schedule else "Policy Wording / Generic")

    if is_schedule:
        text_block = raw_text[:8000]
        doc_type_note = (
            "This appears to be a personalised Policy Schedule. "
            "Extract the actual sum insured, premium, and personal policy details."
        )
    else:
        text_block = _extract_relevant_sections(raw_text, max_chars=12000)
        doc_type_note = (
            "This appears to be policy information from an insurer website or brochure. "
            "Extract whatever financial and clause details are present. "
            "Return null for fields not mentioned."
        )

    _redaction = redact_pii(text_block)
    text_block = _redaction.sanitized_text
    if _redaction.redaction_count > 0:
        logger.info("[PII] Redacted %d items from text before extraction.", _redaction.redaction_count)

    prompt = _EXTRACTION_PROMPT_TEMPLATE.format(
        doc_type_note=doc_type_note,
        text_block=text_block,
    )

    extracted = generate_json(prompt)

    logger.info("=== TEXT EXTRACTION RESULTS ===")
    logger.info("Policy: %s | Carrier: %s", extracted.get("policy_name"), extracted.get("carrier"))
    logger.info("Sum Insured: %s | Premium: %s", extracted.get("sum_insured"), extracted.get("premium_annual"))
    logger.info("Co-payment: %s%% | Room Rent: %s", extracted.get("co_payment"), extracted.get("room_rent_limit"))
    logger.info("===============================")

    extracted["_doc_type"] = "schedule" if is_schedule else "wording"
    return extracted
