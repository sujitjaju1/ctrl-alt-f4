"""
ClauseWise — Dispute Resolution Chatbot

Flow (max 2 user turns before analysis):
  Turn 0: Bot greets and asks user to describe the full situation freely.
  Turn 1: User sends their description. Bot extracts all facts it can,
          lists what's missing in one block, and invites the user to fill
          any gaps they know — or just say "proceed".
  Turn 2: Bot extracts anything new, then runs full analysis regardless
          of what's still missing.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid
import logging

from core.gemini_client import generate_json
from core.pii_redactor import redact_pii, restore_petition_pii

logger = logging.getLogger(__name__)

# ─── Category overturnal priors ───────────────────────────────────────────────

CATEGORY_PRIORS = {
    "PED":              60,
    "waiting_period":   70,
    "room_rent":        65,
    "consumables":      72,
    "non_disclosure":   30,
    "exclusion":        25,
    "late_filing":      35,
    "documentation":    55,
    "sub_limit":        50,
    "fraud":            10,
    "network_hospital": 60,
    "amount_mismatch":  65,
    "unknown":          45,
}

# Human-friendly labels for missing fields (shown to user)
FIELD_LABELS = {
    "insurer":                    "Insurance company name",
    "policy_type":                "Type of policy (health/life/car)",
    "policy_start_date":          "When you first bought the policy",
    "illness_treatment":          "Medical condition or treatment involved",
    "rejection_reason_raw":       "Exact reason insurer gave for rejection",
    "claim_amount":               "Total claim amount submitted",
    "ped_disclosed":              "Whether you disclosed pre-existing conditions at policy purchase",
    "claim_type":                 "Cashless or reimbursement claim",
    "rejection_letter_available": "Whether you have the rejection letter/email",
    "urgency_level":              "How urgent your situation is",
    "amount_approved":            "Amount approved (if partial)",
    "ped_waiting_completed":      "Whether the waiting period has been completed",
}

# IRDAI search queries per rejection category
REGULATION_QUERIES = {
    "PED": [
        "IRDAI pre-existing disease waiting period cap 36 months circular 2020",
        "IRDAI health insurance PED standardization consumer rights India",
    ],
    "waiting_period": [
        "IRDAI waiting period health insurance circular consumer protection",
        "IRDAI specific disease waiting period ombudsman ruling",
    ],
    "room_rent": [
        "IRDAI room rent proportionate deduction circular consumer complaint",
        "IRDAI health insurance room rent sub-limit ombudsman India",
    ],
    "non_disclosure": [
        "IRDAI non-disclosure insurance claim burden of proof insurer circular",
        "insurance ombudsman non-disclosure repudiation consumer protection India",
    ],
    "exclusion": [
        "IRDAI standard health insurance exclusions circular 2016 consumer rights",
        "insurance ombudsman exclusion clause challenge India",
    ],
    "consumables": [
        "IRDAI consumables non-medical items health claim reimbursement circular",
        "IRDAI PPE kit gloves health insurance excluded items India",
    ],
    "late_filing": [
        "IRDAI claim intimation period health insurance 24 hours circular",
        "insurance ombudsman late filing claim rejection consumer rights India",
    ],
    "documentation": [
        "IRDAI claim documents health insurance standard list circular",
        "insurance ombudsman documentation dispute consumer protection India",
    ],
    "sub_limit": [
        "IRDAI health insurance sub-limits capping circular consumer rights",
        "ombudsman sub-limit dispute health insurance India",
    ],
    "fraud": [
        "IRDAI insurance fraud investigation burden of proof consumer rights India",
        "ombudsman fraud allegation repudiation standard of proof India",
    ],
    "network_hospital": [
        "IRDAI cashless network hospital denial consumer rights circular",
        "insurance ombudsman cashless denied network hospital India",
    ],
    "amount_mismatch": [
        "IRDAI claim settlement amount dispute consumer protection India",
        "insurance ombudsman partial claim settlement grievance India",
    ],
    "unknown": [
        "IRDAI health insurance claim rejection consumer rights policyholders India",
        "IRDAI protection of policyholders interests regulations 2017",
    ],
}

# Court precedent search queries per rejection category
PRECEDENT_QUERIES = {
    "PED": [
        "India High Court judgment policyholder wins pre-existing disease insurance claim rejection",
        "Supreme Court India insurance claim pre-existing condition ruled in favour policyholder site:indiankanoon.org OR site:livelaw.in",
    ],
    "waiting_period": [
        "India court judgment insurance claim rejected waiting period policyholder won NCDRC",
        "NCDRC ruling waiting period insurance claim dispute policyholder favour",
    ],
    "room_rent": [
        "India court insurance claim room rent sub-limit proportionate deduction judgment policyholder favour NCDRC",
        "consumer forum insurance room rent deduction overturned India judgment",
    ],
    "non_disclosure": [
        "India High Court insurance claim non-disclosure misrepresentation policyholder favourable ruling burden of proof",
        "NCDRC non-disclosure repudiation insurance policyholder won burden of proof insurer",
    ],
    "network_hospital": [
        "India court insurance cashless claim denial network hospital judgment consumer forum policyholder won",
        "NCDRC cashless denial insurance hospital India policyholder favour",
    ],
    "sub_limit": [
        "India court insurance claim sub-limit proportionate deduction judgment policyholder won NCDRC",
        "NCDRC sub-limit insurance claim policyholder favour consumer forum India",
    ],
    "exclusion": [
        "India High Court insurance claim exclusion clause overturned policyholder won judgment",
        "NCDRC exclusion clause insurance claim consumer forum India policyholder favour",
    ],
    "fraud": [
        "India court insurance fraud allegation rejected policyholder won wilful negligence burden of proof",
        "NCDRC insurance fraud repudiation policyholder won burden of proof insurer India",
    ],
    "documentation": [
        "India court insurance claim rejected documents policyholder won consumer forum NCDRC",
        "NCDRC documentation insurance claim rejection overturned favour policyholder India",
    ],
    "late_filing": [
        "India court insurance claim late filing delay intimation policyholder won consumer forum",
        "NCDRC late intimation insurance claim overturned favour India policyholder",
    ],
    "consumables": [
        "India court insurance consumables PPE non-medical items rejected policyholder won NCDRC",
        "consumer forum insurance consumables deduction overturned India judgment policyholder",
    ],
    "amount_mismatch": [
        "India court insurance partial settlement amount mismatch policyholder won consumer forum",
        "NCDRC partial claim settlement insurance consumer forum India policyholder favour",
    ],
    "unknown": [
        "NCDRC SCDRC judgment insurance claim rejection overturned policyholder India",
        "India court consumer forum insurance claim rejected overturned judgment policyholder won",
    ],
}


# ─── Session ──────────────────────────────────────────────────────────────────

@dataclass
class DisputeSession:
    session_id: str
    messages: list = field(default_factory=list)       # [{role: "bot"|"user", content}]
    facts: dict = field(default_factory=dict)           # accumulated structured facts
    turn: int = 0                                       # how many user messages received
    stage: str = "intake"                               # intake | analyzing | complete
    analysis: Optional[dict] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    redaction_maps: list = field(default_factory=list)  # per-turn {placeholder: original}
    total_redacted: int = 0                             # running PII replacement count


def _merge_redaction_maps(session: "DisputeSession") -> dict:
    """Merge all per-turn redaction maps accumulated during the session."""
    merged: dict = {}
    for m in session.redaction_maps:
        merged.update(m)
    return merged


def create_session() -> DisputeSession:
    session = DisputeSession(session_id=str(uuid.uuid4()))
    opening = (
        "I'm sorry your claim was rejected — that can be really stressful. "
        "I'm here to help you understand where you stand legally and what to do next.\n\n"
        "**Please describe your situation in your own words.** Tell me:\n"
        "— Which insurer and what type of policy\n"
        "— What the claim was for\n"
        "— What reason the insurer gave for rejecting it\n"
        "— Anything else you think is relevant\n\n"
        "Don't worry about being formal — just explain what happened as you'd tell a friend."
    )
    session.messages.append({"role": "bot", "content": opening})
    return session


# ─── Fact extraction ──────────────────────────────────────────────────────────

def extract_all_facts(user_msg: str, existing_facts: dict) -> dict:
    """
    Extract every useful field from a free-form user message.
    Normalises layman language to structured fields.
    """
    existing = {k: v for k, v in existing_facts.items() if not k.startswith("_")}

    # Build context from any uploaded documents stored in the session
    doc_sections = []
    for key, label in [
        ("_rejection_letter_text", "REJECTION LETTER"),
        ("_policy_schedule_text", "POLICY SCHEDULE"),
        ("_policy_wording_text", "POLICY WORDING"),
    ]:
        text = existing_facts.get(key, "")
        if text:
            doc_sections.append(f"--- {label} (uploaded document) ---\n{text[:2500]}")
    doc_context = (
        "\n\nAdditionally, the user has uploaded the following documents. "
        "Treat these as authoritative — extract facts from them and override any conflicting user statement:\n\n"
        + "\n\n".join(doc_sections)
    ) if doc_sections else ""

    prompt = f"""You are an expert at understanding Indian insurance dispute cases from plain-language descriptions.

The user wrote: "{user_msg}"{doc_context}

Extract every useful fact from this message. Return ONLY fields you can confidently infer — never guess or fabricate.

Fields to extract:
  insurer: string  (company name, e.g. "HDFC Ergo", "Star Health")
  policy_type: string  (e.g. "Individual Health", "Family Floater", "Life")
  policy_start_date: string  (year or date, e.g. "2019", "March 2021")
  renewal_continuity: "continuous" | "gap" | null
  hospitalization_date: string
  illness_treatment: string  (medical condition or procedure)
  rejection_date: string
  rejection_reason_raw: string  (preserve the insurer's exact words if quoted)
  rejection_reason_category: one of [PED, waiting_period, non_disclosure, exclusion, sub_limit, room_rent, consumables, late_filing, documentation, fraud, network_hospital, amount_mismatch, unknown]
  claim_amount: string  (e.g. "₹2.5 lakhs", "1,80,000")
  amount_approved: string | null
  ped_disclosed: boolean  (true = disclosed at purchase; false = did not)
  ped_waiting_completed: boolean  (true = 3+ year waiting period done)
  docs_submitted_on_time: boolean
  claim_type: "cashless" | "reimbursement"
  prior_claim_history: string | boolean
  rejection_letter_available: boolean
  urgency_level: "bills_pending" | "bills_paid" | "legal_escalation" | "exploring"

Normalisation rules — apply these:
  "BP was old issue" / "sugar existed before" / "they said it was there earlier" → rejection_reason_category: "PED"
  "2 years not completed" / "waiting period nahi hua" → rejection_reason_category: "waiting_period"
  "room was bigger" / "deluxe room" / "room limit crossed" → rejection_reason_category: "room_rent"
  "I hid" / "I did not tell them" / "non-disclosure" / "they say I lied about" → ped_disclosed: false, rejection_reason_category: "non_disclosure"
  "gloves/cotton/PPE not covered" → rejection_reason_category: "consumables"
  "filed late" / "informed them after many days" → rejection_reason_category: "late_filing"
  "documents missing" / "reports not submitted" → rejection_reason_category: "documentation"
  "cashless" → claim_type: "cashless"
  "paid myself" / "reimbursement" / "paid out of pocket" → claim_type: "reimbursement"
  "yes I disclosed" / "I mentioned on the form" / "they knew" → ped_disclosed: true
  "hospital bills pending" / "urgent" / "hospital asking money" → urgency_level: "bills_pending"
  "already paid" / "cleared the bill" → urgency_level: "bills_paid"
  "want legal action" / "going to court" → urgency_level: "legal_escalation"

Already collected (update only if user is correcting):
{existing}

Return a JSON object with only newly extracted or updated fields. Return empty {{}} if nothing new found. No explanation."""

    try:
        result = generate_json(prompt)
        if isinstance(result, dict):
            return {k: v for k, v in result.items() if v is not None}
        return {}
    except Exception as e:
        logger.error(f"extract_all_facts failed: {e}")
        return {}


def is_valid_insurance_input(user_msg: str) -> bool:
    """
    Return True only if the message contains a genuine attempt to describe
    an insurance dispute. Rejects gibberish, random characters, and completely
    off-topic content without consuming an analysis turn.
    """
    msg = user_msg.strip()
    # Hard length gate — nothing meaningful under 8 chars
    if len(msg) < 8:
        return False

    # Check character entropy: if the string is mostly random non-word chars
    # or has no spaces and is long (keyboard mashing), reject early
    words = msg.split()
    if len(words) == 1 and len(msg) > 10:
        # Single "word" longer than 10 chars with no spaces → likely gibberish
        alpha = sum(c.isalpha() for c in msg)
        if alpha / len(msg) < 0.7:
            return False

    prompt = f"""A user typed this to an insurance dispute resolution chatbot:

"{msg}"

Does this message contain any genuine attempt to describe an insurance situation? This includes:
- Mentioning a claim, rejection, insurer, policy, hospital, treatment, premium, coverage
- Expressing frustration about denied insurance even informally
- Asking about rights after a claim was rejected
- Any medical condition + insurance context

Return ONLY this JSON — nothing else:
{{"valid": true}} or {{"valid": false}}

Return false for: random characters, keyboard mashing (e.g. "asdfgh", "xyzpqr"), gibberish strings with no insurance meaning, single unrelated words.
Return true even for broken English or very vague descriptions if there is any insurance intent."""

    try:
        result = generate_json(prompt)
        return bool(result.get("valid", True))  # fail-open: don't block genuine users
    except Exception:
        return True  # network/LLM error → let it through


def has_minimum_facts(facts: dict) -> bool:
    """
    Returns True if we have at least one real insurance fact to analyse.
    Prevents analysis from running on sessions with zero extracted data.
    """
    key_fields = [
        "insurer", "rejection_reason_raw", "illness_treatment",
        "claim_amount", "policy_type", "rejection_reason_category",
    ]
    filled = [
        f for f in key_fields
        if facts.get(f) and facts[f] not in ("unknown", "", None)
    ]
    return len(filled) >= 1


def identify_missing_fields(facts: dict) -> list[tuple[str, str]]:
    """
    Return list of (field_key, human_label) for fields that are missing
    AND would meaningfully improve the analysis.
    """
    helpful_fields = [
        "insurer",
        "rejection_reason_raw",
        "claim_amount",
        "ped_disclosed",
        "policy_start_date",
        "illness_treatment",
        "claim_type",
        "rejection_letter_available",
        "urgency_level",
    ]
    missing = []
    for key in helpful_fields:
        if key not in facts:
            missing.append((key, FIELD_LABELS.get(key, key)))
    return missing


# ─── Analysis pipeline ────────────────────────────────────────────────────────

def classify_rejection(facts: dict) -> str:
    existing = facts.get("rejection_reason_category", "unknown")
    if existing and existing != "unknown":
        return existing

    reason = facts.get("rejection_reason_raw", "")
    illness = facts.get("illness_treatment", "")
    if not reason and not illness:
        return "unknown"

    prompt = f"""Classify this insurance claim rejection into exactly one category.

Rejection reason: "{reason}"
Medical condition: "{illness}"

Categories:
  PED           — condition is pre-existing / existed before policy
  waiting_period — waiting period not completed
  non_disclosure — policyholder allegedly hid info at purchase
  exclusion      — treatment specifically excluded from policy
  sub_limit      — procedure cap or sub-limit exceeded
  room_rent      — room category or rent limit issue
  consumables    — non-medical items not covered
  late_filing    — claim filed after the allowed window
  documentation  — missing or insufficient documents
  fraud          — insurer suspects fraud / misrepresentation
  network_hospital — hospital not in network or cashless denied
  amount_mismatch — dispute over payable amount calculation
  unknown        — cannot determine

Return JSON: {{"category": "<one of the above>"}}"""

    try:
        result = generate_json(prompt)
        return result.get("category", "unknown")
    except Exception:
        return "unknown"


def search_irdai_regulations(category: str, facts: dict) -> list:
    queries = REGULATION_QUERIES.get(category, REGULATION_QUERIES["unknown"])
    snippets = []

    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            for query in queries[:2]:
                for r in list(ddgs.text(query, max_results=4)):
                    snippets.append(
                        f"Title: {r.get('title','')}\nText: {r.get('body','')}\nSource: {r.get('href','')}"
                    )
    except Exception as e:
        logger.warning(f"DuckDuckGo failed ({e}). Using LLM knowledge only.")

    snippets_text = "\n\n---\n\n".join(snippets[:6]) if snippets else \
        "No live search results — use your own knowledge of IRDAI regulations."

    prompt = f"""You are an expert on Indian insurance law, IRDAI circulars, and Ombudsman rules.

Case:
  Insurer: {facts.get("insurer", "Unknown")}
  Condition / treatment: {facts.get("illness_treatment", "")}
  Rejection reason: "{facts.get("rejection_reason_raw", "")}"
  Category: {category}

Search results:
{snippets_text}

Using the search results AND your knowledge, identify 2–3 specific IRDAI regulations or rules that protect this consumer.

For each regulation:
  regulation_name: official name / circular reference
  layman_explanation: 1–2 sentences in plain language (no jargon)
  how_it_helps: 1 sentence — how this specifically applies to THIS case

Return a JSON array: [{{"regulation_name":"...","layman_explanation":"...","how_it_helps":"..."}}]"""

    try:
        result = generate_json(prompt)
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            for val in result.values():
                if isinstance(val, list):
                    return val
        return []
    except Exception as e:
        logger.error(f"search_irdai_regulations failed: {e}")
        return []


def search_legal_precedents(category: str, facts: dict) -> dict:
    """
    Search for real Indian court or consumer forum precedents relevant to this rejection type.

    Returns a dict: {"precedents": [...], "fallback_message": str | None}

    Uses DuckDuckGo search results as primary source; falls back to the LLM's
    verified training knowledge of real Indian court cases when search returns nothing.
    The LLM is instructed never to invent case names, courts, years, or citations —
    uncertain fields are set to null rather than guessed.
    If no reliable precedent is found, returns fallback_message instead.
    """
    queries = PRECEDENT_QUERIES.get(category, PRECEDENT_QUERIES["unknown"])
    snippets = []

    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            for query in queries[:2]:
                for r in list(ddgs.text(query, max_results=5)):
                    snippets.append(
                        f"Title: {r.get('title', '')}\n"
                        f"Text: {r.get('body', '')}\n"
                        f"Source: {r.get('href', '')}"
                    )
    except Exception as e:
        logger.warning(f"DuckDuckGo precedent search failed ({e}).")

    snippets_text = (
        "\n\n---\n\n".join(snippets[:8])
        if snippets
        else "No live web search results — use your own verified training knowledge of real Indian court cases."
    )
    rejection_reason = facts.get("rejection_reason_raw", "") or category.replace("_", " ")
    insurer = facts.get("insurer", "the insurer")

    prompt = f"""You are an expert on Indian insurance law, NCDRC rulings, High Court judgments, Supreme Court decisions, and Insurance Ombudsman orders.

The user's insurance claim was rejected. Their situation:
  Rejection reason: "{rejection_reason}"
  Category: {category}
  Insurer: {insurer}

Web search results (may or may not contain case names):
{snippets_text}

YOUR TASK: Identify up to 3 REAL Indian court or consumer forum cases where a policyholder successfully challenged a similar insurance claim rejection.

RULES — follow exactly:
1. Prioritise cases explicitly named in the search results above.
2. You MAY also draw on your training knowledge of real Indian judgments — but ONLY if you are highly confident the case is real, the court name is correct, and the outcome (policyholder won) is correct.
3. If uncertain about the exact case name or citation, set those fields to null — do NOT guess or approximate them.
4. Never invent a case, court name, year, or outcome. A false precedent is worse than none.
5. Only include cases where the policyholder WON or the insurer's rejection was overturned.
6. Include Insurance Ombudsman (Bima Lokpal) orders if you know of relevant ones — they are authoritative for claims under ₹50 lakhs.
7. Prefer: Supreme Court > NCDRC > High Courts (Bombay, Delhi, Madras, Calcutta) > SCDRC > District Forum > Ombudsman.
8. Return an empty array [] if you cannot identify even one case with genuine confidence.

For each real case, extract:
  court: string — official court name (e.g. "National Consumer Disputes Redressal Commission", "Bombay High Court")
  case_name: string or null — parties, exactly as known (null if uncertain)
  year: string or null — year of judgment (null if uncertain)
  what_happened: string — 2-3 plain English sentences: what was rejected, why the policyholder fought, what the court decided
  why_it_applies: string — 1-2 sentences connecting this case to the user's specific situation: rejection reason "{rejection_reason}", insurer {insurer}
  citation: string or null — citation or source URL if available (null if not reliably known)

Return ONLY a JSON array (empty [] if nothing reliable found). No explanation:
[{{"court":"...","case_name":"...","year":"...","what_happened":"...","why_it_applies":"...","citation":"..."}}]"""

    try:
        result = generate_json(prompt)
        precedents = []
        if isinstance(result, list):
            precedents = result
        elif isinstance(result, dict):
            for val in result.values():
                if isinstance(val, list):
                    precedents = val
                    break

        # Validate: only keep entries with populated required fields
        valid = [
            p for p in precedents
            if isinstance(p, dict)
            and p.get("court")
            and p.get("what_happened")
            and len(str(p.get("what_happened", ""))) > 30
        ]

        if valid:
            return {"precedents": valid[:3], "fallback_message": None}

    except Exception as e:
        logger.error(f"search_legal_precedents extraction failed: {e}")

    return {
        "precedents": [],
        "fallback_message": (
            "We were unable to find directly applicable court precedents from our search. "
            "Your case analysis is based on IRDAI regulations above. "
            "For precedent-based legal backing, we recommend consulting a qualified insurance "
            "law advocate who can conduct full legal research."
        ),
    }


def calculate_case_strength(facts: dict, category: str) -> dict:
    score = 0.0
    supporting = []
    weak = []

    # 1. Category prior — 25 pts
    prior = CATEGORY_PRIORS.get(category, 45)
    score += prior * 0.25
    if prior >= 60:
        supporting.append(
            f"'{category.replace('_',' ').title()}' rejections are commonly overturned at the Insurance Ombudsman"
        )
    elif prior <= 30:
        weak.append(
            f"'{category.replace('_',' ').title()}' rejections are harder to challenge — higher burden on consumer"
        )

    # 2. PED disclosure — 20 pts
    ped = facts.get("ped_disclosed")
    if ped is True:
        score += 20
        supporting.append("You disclosed pre-existing conditions honestly when buying the policy")
    elif ped is False:
        weak.append("Non-disclosure at purchase significantly weakens contestability")
    else:
        score += 10

    # 3. Waiting period / tenure — 20 pts
    ped_done   = facts.get("ped_waiting_completed")
    start_date = facts.get("policy_start_date", "")
    if ped_done is True:
        score += 20
        supporting.append("Waiting period appears complete — insurer cannot invoke the PED waiting clause")
    elif ped_done is False:
        weak.append("Incomplete waiting period gives the insurer grounds to deny PED-related claims")
    elif start_date:
        try:
            yr = int("".join(filter(str.isdigit, str(start_date)))[:4])
            if yr <= 2021:
                score += 18
                supporting.append("Policy appears to be 3+ years old — standard PED waiting period likely complete")
            else:
                score += 8
                weak.append("Policy may be relatively new — verify whether the waiting period is complete")
        except Exception:
            score += 10
    else:
        score += 10

    # 4. Documentation — 15 pts
    docs = facts.get("docs_submitted_on_time")
    if docs is True:
        score += 15
        supporting.append("All documents were submitted on time")
    elif docs is False:
        score += 3
        weak.append("Late or incomplete documentation may have contributed to the rejection")
    else:
        score += 8

    # 5. Rejection letter — 10 pts
    letter = facts.get("rejection_letter_available")
    if letter is True:
        score += 10
        supporting.append("You have the rejection letter — essential for filing an Ombudsman complaint")
    elif letter is False:
        score += 2
        weak.append("Request the rejection letter in writing from the insurer before proceeding")
    else:
        score += 5

    # 6. Claim type — 10 pts
    if facts.get("claim_type") == "reimbursement":
        score += 10
        supporting.append("Reimbursement claims leave a clear paper trail of bills and receipts")
    else:
        score += 7

    final = min(100, max(0, round(score)))
    if final >= 81:
        bucket, label = "highly_likely_to_overturn", "Highly Likely to Overturn"
    elif final >= 61:
        bucket, label = "strong", "Strong Case"
    elif final >= 31:
        bucket, label = "contestable", "Contestable"
    else:
        bucket, label = "weak", "Weak — Needs Expert Review"

    return {
        "score":             final,
        "bucket":            bucket,
        "bucket_label":      label,
        "supporting_points": supporting,
        "weak_points":       weak,
    }


def generate_action_plan(facts: dict, score: int, category: str, regulations: list) -> dict:
    reg_lines = "\n".join(
        f"- {r.get('regulation_name','')}: {r.get('how_it_helps','')}"
        for r in regulations
    ) or "General IRDAI consumer protection regulations apply."

    prompt = f"""You are an expert Indian insurance consumer rights advisor.

Case:
  Insurer: {facts.get("insurer", "Unknown")}
  Policy type: {facts.get("policy_type", "Health insurance")}
  Claim amount: {facts.get("claim_amount", "Unknown")}
  Rejection reason: "{facts.get("rejection_reason_raw", "Unknown")}"
  Category: {category}
  Case strength: {score}/100
  Urgency: {facts.get("urgency_level", "exploring")}
  Has rejection letter: {facts.get("rejection_letter_available", "unknown")}

Applicable regulations:
{reg_lines}

Generate a personalized, actionable plan. Tone: empathetic, plain English, no legal jargon.

Return JSON:
{{
  "best_first_action": "The single most important next step (2-3 sentences, specific)",
  "escalation_path": [
    {{"step":1,"action":"Short title","description":"What to do and how","timeline":"Response time"}}
    ... 3-5 steps
  ],
  "deadline_to_act": "Most critical deadline (e.g. '1 year from rejection for Ombudsman')",
  "success_probability": "Honest encouraging estimate (e.g. '65-75% at Ombudsman level')",
  "evidence_checklist": ["Item — why it matters", ...5-7 items],
  "what_not_to_say": ["Mistake that could hurt your case", ...3-4 items],
  "expected_timeline": "Realistic end-to-end timeline"
}}

Escalation order: 1) Insurer GRO (15 days) → 2) IRDAI IGMS portal → 3) Insurance Ombudsman (most effective, free, <₹50L) → 4) Consumer Court → 5) Legal notice.
Adjust urgency if bills are still pending — front-load fastest path."""

    try:
        result = generate_json(prompt)
        if isinstance(result, dict) and "best_first_action" in result:
            return result
    except Exception as e:
        logger.error(f"generate_action_plan failed: {e}")

    # Minimal fallback
    insurer = facts.get("insurer", "your insurer")
    return {
        "best_first_action": f"Send a written complaint to {insurer}'s Grievance Redressal Officer (GRO) citing your policy number, claim number, and the rejection reason. Request reconsideration under IRDAI regulations.",
        "escalation_path": [
            {"step": 1, "action": "Insurer GRO complaint", "description": f"Submit formal complaint to {insurer}'s internal GRO. They must respond within 15 days.", "timeline": "15 days"},
            {"step": 2, "action": "IRDAI IGMS Portal",     "description": "If GRO fails, file at igms.irda.gov.in — IRDAI will push the insurer for a response.", "timeline": "15–30 days"},
            {"step": 3, "action": "Insurance Ombudsman",   "description": "Most effective step for claims under ₹50 lakhs. Free, faster than court (3–6 months), and insurers usually comply.", "timeline": "3–6 months"},
            {"step": 4, "action": "Consumer District Forum","description": "If Ombudsman rules against you — can also award compensation for harassment.", "timeline": "6–12 months"},
        ],
        "deadline_to_act": "You have 1 year from the date of final rejection to file with the Insurance Ombudsman. Do not miss this.",
        "success_probability": f"{'65–75%' if score >= 60 else '40–55%' if score >= 40 else '20–35%'} chance of at least partial success at Ombudsman level.",
        "evidence_checklist": [
            "Original rejection letter — the most critical document",
            "Policy document and certificate of insurance",
            "Original claim form submitted",
            "Hospital bills, discharge summary, and medical records",
            "Proof of premium payments",
            "All correspondence with the insurer (emails, letters, WhatsApp screenshots)",
        ],
        "what_not_to_say": [
            "Don't admit you knew about a condition but didn't disclose it",
            "Don't accept verbal assurances — get everything in writing",
            "Don't say 'I thought it wasn't important to mention'",
        ],
        "expected_timeline": "3–6 months at Ombudsman level; 12–18 months if it goes to Consumer Court.",
    }


def generate_petition_content(session: "DisputeSession") -> dict:
    if not session.analysis:
        raise ValueError("Analysis not complete.")

    facts    = session.facts
    analysis = session.analysis
    regs     = analysis.get("regulations", [])
    strength = analysis.get("case_strength", {})
    prec_data   = analysis.get("legal_precedents", {})
    precedents  = prec_data.get("precedents", []) if isinstance(prec_data, dict) else []

    reg_lines = "\n".join(
        f"- {r.get('regulation_name','')}: {r.get('layman_explanation','')}"
        for r in regs
    )

    prec_lines = ""
    if precedents:
        prec_lines = "\n".join(
            f"- {p.get('case_name','Case')} ({p.get('court','')} {p.get('year','')}): {p.get('what_happened','')}"
            for p in precedents
        )

    prec_section = (
        f"\nCourt precedents in policyholder's favour (weave into grounds where relevant):\n{prec_lines}"
        if prec_lines else ""
    )

    prompt = f"""Draft a formal Insurance Ombudsman petition.

Case:
  Insurer: {facts.get("insurer","Unknown")}
  Policy type: {facts.get("policy_type","Health Insurance")}
  Treatment: {facts.get("illness_treatment","")}
  Claim amount: {facts.get("claim_amount","")}
  Rejection reason: "{facts.get("rejection_reason_raw","")}"
  Category: {analysis.get("rejection_category","")}
  Case strength: {strength.get("score",0)}/100

Regulations:
{reg_lines}
{prec_section}
Supporting points: {strength.get("supporting_points",[])}

Return JSON with exact keys:
{{
  "subject": "Formal subject line",
  "introduction": "Opening paragraph (3-4 sentences)",
  "ground_1": "First legal ground citing IRDAI regulation (3-5 sentences)",
  "ground_2": "Second ground — factual/timeline argument, and if a court precedent is available reference it here (3-5 sentences)",
  "ground_3": "Third ground if applicable (3-5 sentences)",
  "relief_sought": "Full claim amount + 9% interest + costs",
  "closing": "Closing declaration (2-3 sentences)"
}}"""

    # Accumulated redaction map for the entire session
    session_redaction_map = _merge_redaction_maps(session)

    try:
        result = generate_json(prompt)
        if isinstance(result, dict) and "subject" in result:
            result["dss_score"] = float(strength.get("score", 0))
            result["legal_precedents"] = precedents
            # Restore real PII values in the final petition (safe to include in PDF)
            return restore_petition_pii(result, session_redaction_map)
    except Exception as e:
        logger.error(f"generate_petition_content failed: {e}")

    fallback = {
        "subject":      f"Complaint Against Wrongful Repudiation — {facts.get('insurer','Insurer')}",
        "introduction": f"I am filing this complaint against {facts.get('insurer','the insurer')} for wrongful repudiation of my claim of {facts.get('claim_amount','the claimed amount')}. The stated rejection reason was: \"{facts.get('rejection_reason_raw','')}\".",
        "ground_1":     regs[0].get("how_it_helps","The rejection violates IRDAI policyholder protection regulations.") if regs else "The rejection violates IRDAI (Protection of Policyholders' Interests) Regulations, 2017.",
        "ground_2":     regs[1].get("how_it_helps","The insurer has not met its burden of proof.") if len(regs) > 1 else "The insurer has failed to provide adequate evidence to support its repudiation.",
        "ground_3":     regs[2].get("how_it_helps") if len(regs) > 2 else None,
        "relief_sought": f"Full settlement of {facts.get('claim_amount','the claim')}, interest at 9% per annum from rejection date, and complaint costs.",
        "closing":      "I declare all information above is true. I respectfully request appropriate relief.",
        "dss_score":    float(strength.get("score", 0)),
        "legal_precedents": precedents,
    }
    return restore_petition_pii(fallback, session_redaction_map)


def generate_gro_email_content(session: "DisputeSession") -> dict:
    """Generate a personalized GRO complaint email based on the session facts."""
    if not session.analysis:
        raise ValueError("Analysis not complete.")

    facts    = session.facts
    analysis = session.analysis
    regs     = analysis.get("regulations", [])
    reg_cite = regs[0].get("regulation_name", "IRDAI (Protection of Policyholders' Interests) Regulations, 2017") if regs else "IRDAI (Protection of Policyholders' Interests) Regulations, 2017"

    prompt = f"""Draft a formal Grievance Redressal Officer (GRO) complaint email.

Case:
  Insurer: {facts.get("insurer", "Unknown")}
  Policy type: {facts.get("policy_type", "Health Insurance")}
  Claim amount: {facts.get("claim_amount", "Unknown")}
  Rejection reason: "{facts.get("rejection_reason_raw", "Unknown")}"
  Treatment: {facts.get("illness_treatment", "")}
  Has rejection letter: {facts.get("rejection_letter_available", "unknown")}

Applicable regulation: {reg_cite}

Write a firm, polite, formal complaint email requesting reconsideration. Mention:
- The exact rejection reason and why it is incorrect
- The applicable IRDAI regulation that supports the claim
- That the insurer must respond within 15 days under IRDAI (Protection of Policyholders' Interests) Regulations 2017
- Request for written reconsideration or escalation to IRDAI IGMS if unresolved

Return JSON:
{{
  "insurer": "insurer name",
  "subject": "Formal subject line (e.g. Complaint Against Wrongful Rejection of Claim No. [CLAIM NUMBER])",
  "policy_number": "[POLICY NUMBER]",
  "claim_number": "[CLAIM NUMBER]",
  "rejection_date": "[REJECTION DATE]",
  "claim_amount": "{facts.get("claim_amount", "[CLAIM AMOUNT]")}",
  "body_paragraphs": ["paragraph 1", "paragraph 2", "paragraph 3", "paragraph 4"]
}}

body_paragraphs: 3-4 paragraphs — opening (who you are + what happened), rejection dispute (why it is wrong + regulation), demand (reconsideration in 15 days or escalation), closing."""

    session_redaction_map = _merge_redaction_maps(session)

    try:
        result = generate_json(prompt)
        if isinstance(result, dict) and "body_paragraphs" in result:
            return restore_petition_pii(result, session_redaction_map)
    except Exception as e:
        logger.error(f"generate_gro_email_content failed: {e}")

    insurer = facts.get("insurer", "your insurer")
    fallback = {
        "insurer": insurer,
        "subject": f"Complaint Against Wrongful Repudiation of Insurance Claim — Request for Reconsideration",
        "policy_number": "[POLICY NUMBER]",
        "claim_number": "[CLAIM NUMBER]",
        "rejection_date": "[REJECTION DATE]",
        "claim_amount": facts.get("claim_amount", "[CLAIM AMOUNT]"),
        "body_paragraphs": [
            f"I am writing to formally complain against the wrongful repudiation of my insurance claim by {insurer}. My claim of {facts.get('claim_amount', 'the claimed amount')} was rejected with the stated reason: \"{facts.get('rejection_reason_raw', 'as mentioned in your rejection letter')}\".",
            f"I firmly contest this rejection. {reg_cite} clearly protects policyholders from unjust repudiation. The rejection reason provided does not meet the legal threshold required under applicable IRDAI regulations.",
            f"I hereby request you to kindly reconsider my claim and provide a written response within 15 days as mandated under IRDAI (Protection of Policyholders' Interests) Regulations, 2017. Failure to resolve this within the stipulated timeframe will compel me to file a formal complaint on the IRDAI IGMS portal (igms.irda.gov.in) and approach the Insurance Ombudsman.",
            "I expect a prompt and fair resolution of this matter.",
        ],
    }
    return restore_petition_pii(fallback, session_redaction_map)


def generate_igms_complaint_content(session: "DisputeSession") -> dict:
    """Generate a pre-filled IRDAI IGMS complaint document based on the session facts."""
    if not session.analysis:
        raise ValueError("Analysis not complete.")

    facts    = session.facts
    analysis = session.analysis
    regs     = analysis.get("regulations", [])
    category = analysis.get("rejection_category", "unknown")

    reg_lines = "\n".join(
        f"- {r.get('regulation_name','')}: {r.get('how_it_helps','')}"
        for r in regs
    ) or "General IRDAI consumer protection regulations apply."

    _CATEGORY_COMPLAINT_TYPES = {
        "PED":              "Wrongful repudiation citing pre-existing disease",
        "waiting_period":   "Wrongful rejection citing waiting period",
        "room_rent":        "Unjust deduction citing room rent sub-limit",
        "consumables":      "Rejection of consumables not excluded by IRDAI",
        "non_disclosure":   "Wrongful repudiation citing alleged non-disclosure",
        "exclusion":        "Claim rejected under disputed exclusion clause",
        "late_filing":      "Claim rejected citing alleged late filing",
        "documentation":    "Claim rejected citing documentation deficiency",
        "sub_limit":        "Partial rejection due to unjust sub-limit application",
        "fraud":            "Alleged fraudulent claim — wrongful accusation",
        "network_hospital": "Cashless denied at network hospital",
        "amount_mismatch":  "Approved amount lower than claimed amount",
        "unknown":          "Wrongful repudiation of insurance claim",
    }
    complaint_type = _CATEGORY_COMPLAINT_TYPES.get(category, "Wrongful repudiation of insurance claim")

    prompt = f"""Draft an IRDAI IGMS portal complaint document.

Case:
  Insurer: {facts.get("insurer", "Unknown")}
  Policy type: {facts.get("policy_type", "Health Insurance")}
  Claim amount: {facts.get("claim_amount", "Unknown")}
  Rejection reason: "{facts.get("rejection_reason_raw", "Unknown")}"
  Complaint type: {complaint_type}

Regulations:
{reg_lines}

Return JSON:
{{
  "insurer": "insurer name",
  "policy_type": "policy type",
  "policy_number": "[POLICY NUMBER]",
  "claim_amount": "{facts.get("claim_amount", "[CLAIM AMOUNT]")}",
  "complaint_type": "{complaint_type}",
  "complaint_description": "Clear, factual 3-4 sentence description of what happened and why the rejection was wrong",
  "facts": ["fact 1", "fact 2", "fact 3", "fact 4"],
  "relief_sought": "Full settlement of claim amount + 9% interest from date of rejection"
}}

facts: 3-5 bullet-style factual statements about the case that support the complaint."""

    session_redaction_map = _merge_redaction_maps(session)

    try:
        result = generate_json(prompt)
        if isinstance(result, dict) and "complaint_description" in result:
            return restore_petition_pii(result, session_redaction_map)
    except Exception as e:
        logger.error(f"generate_igms_complaint_content failed: {e}")

    insurer = facts.get("insurer", "the insurer")
    fallback = {
        "insurer": insurer,
        "policy_type": facts.get("policy_type", "Health Insurance"),
        "policy_number": "[POLICY NUMBER]",
        "claim_amount": facts.get("claim_amount", "[CLAIM AMOUNT]"),
        "complaint_type": complaint_type,
        "complaint_description": f"My claim of {facts.get('claim_amount', 'the claimed amount')} was wrongfully rejected by {insurer} citing: \"{facts.get('rejection_reason_raw', 'as per rejection letter')}\". This rejection is unjustified and violates applicable IRDAI regulations. Despite the policy being in force and all premiums paid, my legitimate claim has been denied without adequate grounds.",
        "facts": [
            f"Policy with {insurer} was active at the time of the claim.",
            f"Claim of {facts.get('claim_amount', '[CLAIM AMOUNT]')} was submitted for {facts.get('illness_treatment', 'the treatment/event in question')}.",
            f"Rejection reason given: \"{facts.get('rejection_reason_raw', '[REJECTION REASON]')}\".",
            "The insurer failed to provide adequate evidence to support the repudiation as required under IRDAI regulations.",
            regs[0].get("how_it_helps", "Applicable IRDAI regulations support the validity of this claim.") if regs else "Applicable IRDAI regulations support the validity of this claim.",
        ],
        "relief_sought": f"Full settlement of {facts.get('claim_amount', 'the claim amount')} along with interest at 9% per annum from the date of rejection, and reimbursement of any additional expenses incurred due to the wrongful rejection.",
    }
    return restore_petition_pii(fallback, session_redaction_map)


def generate_consumer_complaint_content(session: "DisputeSession") -> dict:
    """Generate a Consumer Protection Act 2019 complaint based on the session facts."""
    if not session.analysis:
        raise ValueError("Analysis not complete.")

    facts    = session.facts
    analysis = session.analysis
    regs     = analysis.get("regulations", [])
    strength = analysis.get("case_strength", {})

    reg_grounds = "\n".join(
        f"- {r.get('regulation_name','')}: {r.get('how_it_helps','')}"
        for r in regs
    ) or "IRDAI consumer protection regulations were violated."

    prompt = f"""Draft a Consumer Protection Act 2019 complaint for a District Consumer Disputes Redressal Commission.

Case:
  Insurer: {facts.get("insurer", "Unknown")}
  Policy type: {facts.get("policy_type", "Health Insurance")}
  Claim amount: {facts.get("claim_amount", "Unknown")}
  Rejection reason: "{facts.get("rejection_reason_raw", "Unknown")}"
  Case strength: {strength.get("score", 0)}/100

Applicable regulations:
{reg_grounds}

Return JSON:
{{
  "insurer": "insurer name",
  "complainant_placeholder": "[Your Full Name]",
  "claim_amount": "{facts.get("claim_amount", "[CLAIM AMOUNT]")}",
  "subject": "Formal case subject line",
  "facts_of_case": ["fact 1", "fact 2", "fact 3", "fact 4", "fact 5"],
  "cause_of_action": "One paragraph describing the cause of action",
  "grounds": ["ground 1 (IRDAI regulation)", "ground 2 (Consumer Protection Act s.2(11) deficiency of service)", "ground 3 (factual)"],
  "relief": ["Relief item 1 — full claim amount", "Relief item 2 — interest at 9% p.a.", "Relief item 3 — compensation for harassment", "Relief item 4 — litigation costs"]
}}

grounds: must include Consumer Protection Act 2019 Section 2(11) deficiency-of-service ground and at least one IRDAI regulation ground.
facts_of_case: numbered facts establishing the timeline and basis for the complaint."""

    session_redaction_map = _merge_redaction_maps(session)

    try:
        result = generate_json(prompt)
        if isinstance(result, dict) and "facts_of_case" in result:
            return restore_petition_pii(result, session_redaction_map)
    except Exception as e:
        logger.error(f"generate_consumer_complaint_content failed: {e}")

    insurer = facts.get("insurer", "the insurer")
    irdai_ground = regs[0].get("how_it_helps", "The rejection violates IRDAI (Protection of Policyholders' Interests) Regulations, 2017.") if regs else "The rejection violates IRDAI (Protection of Policyholders' Interests) Regulations, 2017."
    fallback = {
        "insurer": insurer,
        "complainant_placeholder": "[Your Full Name]",
        "claim_amount": facts.get("claim_amount", "[CLAIM AMOUNT]"),
        "subject": f"Complaint Against Wrongful Repudiation of Insurance Claim by {insurer}",
        "facts_of_case": [
            f"The complainant holds a {facts.get('policy_type','health insurance')} policy with {insurer}.",
            f"A claim of {facts.get('claim_amount','[CLAIM AMOUNT]')} was submitted for {facts.get('illness_treatment','the treatment/event in question')}.",
            f"The opposite party rejected the claim citing: \"{facts.get('rejection_reason_raw','[REJECTION REASON]')}\".",
            "The complainant has paid all premiums on time and the policy was active at the time of the claim.",
            "Despite repeated requests, the opposite party has not provided adequate justification for the rejection.",
        ],
        "cause_of_action": f"The cause of action arose when {insurer} wrongfully repudiated the complainant's legitimate insurance claim, constituting a deficiency in service under Section 2(11) of the Consumer Protection Act, 2019, and a violation of applicable IRDAI regulations.",
        "grounds": [
            irdai_ground,
            "The rejection constitutes deficiency of service under Section 2(11) of the Consumer Protection Act, 2019, as the opposite party failed to honour a valid claim despite the policy being in force.",
            f"The opposite party has not discharged its burden of proof to justify the repudiation as required under applicable insurance law.",
        ],
        "relief": [
            f"Direct the opposite party to settle the claim in full: {facts.get('claim_amount','[CLAIM AMOUNT]')}",
            "Award interest at 9% per annum from the date of wrongful rejection until actual payment.",
            "Award compensation of ₹50,000 for mental agony, harassment, and financial hardship.",
            "Award litigation costs of ₹10,000.",
        ],
    }
    return restore_petition_pii(fallback, session_redaction_map)


# ─── Main router ──────────────────────────────────────────────────────────────

def process_message(session: DisputeSession, user_msg: str) -> dict:
    """
    Route one user message. Max 2 turns before analysis fires.
    Returns {reply, stage, analysis?}
    """
    if session.stage == "complete":
        return {
            "reply": "Your case assessment is already complete — scroll down to see the full analysis and action plan.",
            "stage": "complete",
            "analysis": session.analysis,
        }

    if session.stage == "analyzing":
        return {"reply": "Still working on your analysis — almost there.", "stage": "analyzing"}

    # ── PII redaction ─────────────────────────────────────────────────────────
    # Sanitize the raw user message BEFORE it reaches any LLM.
    # Placeholders like [NAME_1] are stored in session for petition restoration.
    redaction_result = redact_pii(user_msg)
    safe_msg = redaction_result.sanitized_text
    if redaction_result.redaction_count > 0:
        session.redaction_maps.append(redaction_result.redaction_map)
        session.total_redacted += redaction_result.redaction_count

    # ── Garbage / off-topic guard ─────────────────────────────────────────────
    # "proceed" and similar continuation commands always bypass validation —
    # the user is explicitly asking to analyse with whatever facts are already stored.
    PROCEED_COMMANDS = {"proceed", "go", "go ahead", "continue", "ok", "okay", "yes",
                        "analyse", "analyze", "start", "done", "fine", "next", "submit"}
    is_proceed = safe_msg.strip().lower().rstrip(".,!") in PROCEED_COMMANDS

    # Check BEFORE counting the turn so garbage inputs don't waste turns.
    if not is_proceed and not is_valid_insurance_input(safe_msg):
        invalid_reply = (
            "I couldn't make sense of that — could you describe your insurance situation in a bit more detail?\n\n"
            "For example:\n"
            "• Which insurance company rejected your claim?\n"
            "• What was the treatment or hospitalisation for?\n"
            "• What reason did they give for the rejection?\n\n"
            "Just explain it as you'd tell a friend — no need to be formal."
        )
        session.messages.append({"role": "bot", "content": invalid_reply})
        return {"reply": invalid_reply, "stage": "intake"}

    # Store the sanitized version in chat history (never the raw PII text)
    session.messages.append({"role": "user", "content": safe_msg})
    session.turn += 1

    # Extract facts from the sanitized message
    new_facts = extract_all_facts(safe_msg, session.facts)
    session.facts.update(new_facts)

    # Turn 1 — first description from user
    if session.turn == 1:
        # If we still have zero usable facts after extraction, the message was too
        # vague to analyse — ask for more without burning the turn.
        # Exception: if user explicitly said "proceed", respect that.
        if not is_proceed and not has_minimum_facts(session.facts):
            session.turn -= 1
            session.messages.pop()  # remove the user message added above
            vague_reply = (
                "I didn't get enough details to assess your case. Please tell me:\n\n"
                "• **Which insurer** rejected your claim (e.g. Star Health, HDFC Ergo)\n"
                "• **What the claim was for** (treatment, hospitalisation, etc.)\n"
                "• **What reason** did the insurer give for rejecting it?\n\n"
                "Even a rough description helps — just explain what happened."
            )
            session.messages.append({"role": "bot", "content": vague_reply})
            return {"reply": vague_reply, "stage": "intake"}

        missing = identify_missing_fields(session.facts)

        if not missing:
            # Everything we need is already in the message — go straight to analysis
            return _trigger_analysis(session)

        # Build a friendly "here's what's missing" message
        missing_lines = "\n".join(f"• {label}" for _, label in missing[:6])
        reply = (
            "Thanks for sharing that. I have a good picture of your situation.\n\n"
            "To give you the most accurate assessment, it would help to also know:\n\n"
            f"{missing_lines}\n\n"
            "If you can share any of these details, type them now. "
            "If you don't know some of them — that's completely fine. "
            "Just say **\"proceed\"** (or share whatever you do know) and I'll analyse your case with what you've given me."
        )
        session.messages.append({"role": "bot", "content": reply})
        return {"reply": reply, "stage": "intake"}

    # Turn 2+ — extract anything new, then always proceed to analysis
    # But only if we have at least some facts to work with (skip gate if user said proceed)
    if not is_proceed and not has_minimum_facts(session.facts):
        session.turn -= 1
        session.messages.pop()
        no_facts_reply = (
            "I still don't have enough information to build your case assessment.\n\n"
            "Please share:\n"
            "• The **name of the insurance company**\n"
            "• The **reason given** for rejecting your claim\n"
            "• What the claim was for\n\n"
            "Once I have these basics, I can run your full analysis."
        )
        session.messages.append({"role": "bot", "content": no_facts_reply})
        return {"reply": no_facts_reply, "stage": "intake"}

    return _trigger_analysis(session)


def _trigger_analysis(session: DisputeSession) -> dict:
    """Run the full analysis pipeline and return the result."""
    session.stage = "analyzing"
    transition = (
        "Got it — I have everything I need.\n\n"
        "🔍 Searching live IRDAI regulations, calculating your case strength, "
        "and building your action plan. Give me 20–30 seconds…"
    )
    session.messages.append({"role": "bot", "content": transition})

    try:
        analysis = _run_full_analysis(session)
        session.analysis = analysis
        session.stage    = "complete"

        score  = analysis["case_strength"]["score"]
        label  = analysis["case_strength"]["bucket_label"]
        action = analysis["action_plan"].get("best_first_action", "")
        n_regs = len(analysis.get("regulations", []))
        prec_data = analysis.get("legal_precedents", {})
        n_prec = len(prec_data.get("precedents", [])) if isinstance(prec_data, dict) else 0

        prec_note = (
            f", and found **{n_prec} court precedent{'s' if n_prec != 1 else ''}** where policyholders won similar cases"
            if n_prec > 0 else ""
        )
        completion = (
            f"**Analysis complete.** Your case strength is **{score}/100 — {label}**.\n\n"
            f"I found {n_regs} IRDAI regulation{'s' if n_regs != 1 else ''} that protect you"
            f"{prec_note}. I've also built a personalised action roadmap.\n\n"
            f"**Your most important next step:** {action}\n\n"
            "See your full case assessment, legal protections, and action plan below."
        )
        session.messages.append({"role": "bot", "content": completion})
        return {"reply": completion, "stage": "complete", "analysis": analysis}

    except Exception as e:
        logger.error(f"_run_full_analysis failed: {e}")
        session.stage = "intake"
        err = "I ran into a problem analysing your case. Could you re-send your description? I'll try again."
        session.messages.append({"role": "bot", "content": err})
        return {"reply": err, "stage": "intake"}


def _run_full_analysis(session: DisputeSession) -> dict:
    facts    = session.facts
    category = classify_rejection(facts)
    facts["rejection_reason_category"] = category

    regulations      = search_irdai_regulations(category, facts)
    legal_precedents = search_legal_precedents(category, facts)
    strength         = calculate_case_strength(facts, category)
    action_plan      = generate_action_plan(facts, strength["score"], category, regulations)

    return {
        "case_strength":      strength,
        "regulations":        regulations,
        "legal_precedents":   legal_precedents,
        "action_plan":        action_plan,
        "rejection_category": category,
        "facts":              dict(facts),
    }


# Keep old name as alias for main.py
def run_full_analysis(session: DisputeSession) -> dict:
    return _run_full_analysis(session)


def generate_stage_help(session: "DisputeSession", step_number: int, step_title: str, user_message: str) -> str:
    """
    Generate targeted, step-specific advice for the mini-chat inside the escalation timeline.
    Called when a user says "Need Help" at a specific stage and asks a question.
    """
    facts    = session.facts
    analysis = session.analysis or {}
    category = analysis.get("rejection_category", "unknown")

    step_guides = {
        1: "GRO (Grievance Redressal Officer) complaint to the insurer — the first formal step. Must respond within 15 days under IRDAI regulations.",
        2: "IRDAI IGMS portal complaint — filed at igms.irda.gov.in. IRDAI pushes the insurer to respond within 15–30 days.",
        3: "Insurance Ombudsman petition — most effective and free forum for claims under ₹50 lakhs. Binding on the insurer.",
        4: "Consumer District Forum — under Consumer Protection Act 2019. Can award compensation beyond the claim amount.",
        5: "Legal notice / High Court / further escalation — requires a qualified advocate.",
    }
    step_context = step_guides.get(step_number, step_title)

    prompt = f"""You are an expert Indian insurance consumer rights advisor helping a policyholder at a specific escalation stage.

Case context:
  Insurer: {facts.get("insurer", "Unknown")}
  Policy type: {facts.get("policy_type", "Health Insurance")}
  Rejection reason: "{facts.get("rejection_reason_raw", "Unknown")}"
  Claim amount: {facts.get("claim_amount", "Unknown")}
  Rejection category: {category}
  Current step: Step {step_number} — {step_title}
  What this step involves: {step_context}

User's question: "{user_message}"

Give targeted, actionable advice for exactly this step. Be specific — mention documents to include, deadlines, how to phrase things.
Keep it under 4 sentences. Plain English, no jargon. Immediate and practical.

Return JSON: {{"reply": "your advice here"}}"""

    try:
        result = generate_json(prompt)
        if isinstance(result, dict):
            return result.get("reply", "")
        return str(result) if result else ""
    except Exception as e:
        logger.error(f"generate_stage_help failed: {e}")
        fallbacks = {
            1: "Draft your GRO complaint citing your policy number, claim number, and the specific IRDAI regulation the insurer violated. Keep it factual and firm — demand a written response within 15 days.",
            2: "Log in to igms.irda.gov.in, select your insurer, choose 'Claim Settlement' as the complaint type, and attach your rejection letter and policy document.",
            3: "Your petition should state the facts chronologically, cite the IRDAI regulation violated, and request full claim settlement plus 9% interest. Keep it under 3 pages.",
            4: "File at the District Consumer Forum in the jurisdiction where your insurer's branch is located. Filing fee is ₹100–500. Attach all correspondence, bills, and the rejection letter.",
        }
        return fallbacks.get(step_number, f"For {step_title}, ensure you have your rejection letter, policy document, and claim form ready. Document everything in writing and retain copies of all correspondence.")
