"""
compare_advisor.py
──────────────────
Enriches a list of comparison results with:
  1. Web search  — IRDAI claim settlement ratio + insurer reputation
  2. LLM verdict — comparative analysis across formula scores, web data,
                   red flags and strengths; produces per-policy reasons
                   and a single recommended flag.

The formula scores (PER, CRP, EV, risk_pts) are already computed by the
engine before this module is called.  This layer adds qualitative context
that pure formulas can't express.
"""

import json
import logging
from duckduckgo_search import DDGS
from .gemini_client import generate_json

logger = logging.getLogger(__name__)


def _web_search_insurer(insurer: str) -> str:
    """Return 1-2 sentence web snippet about claim settlement ratio / reputation."""
    if not insurer or insurer.lower() in ("unknown", ""):
        return ""
    try:
        query = f"{insurer} claim settlement ratio India IRDAI 2024 review"
        with DDGS() as ddgs:
            hits = list(ddgs.text(query, max_results=4))
        snippets = [h.get("body", "") for h in hits if h.get("body")]
        return " | ".join(snippets[:2])[:400]
    except Exception as exc:
        logger.warning("Web search failed for %s: %s", insurer, exc)
        return ""


def enrich_comparison(results: list, scorecards: list) -> list:
    """
    Parameters
    ----------
    results    : list of dicts — formatted comparison rows already built by the
                 /compare-smart endpoint  (keys: insurer, premium, score, copay,
                 caps, restore, recommended)
    scorecards : list of dicts — full engine scorecards (same order as results)

    Returns
    -------
    The same `results` list, mutated in-place, with two new keys added to each:
      • recommendation_reasons : list[str]  — 3 concise bullet points
      • web_insight            : str        — 1-sentence claim-settlement note
    """
    if not results:
        return results

    # ── 1. Web search ─────────────────────────────────────────────────────────
    web_data = {}
    for r in results:
        insurer = r.get("insurer", "")
        web_data[insurer] = _web_search_insurer(insurer)
        logger.info("Web insight for %s: %s", insurer, web_data[insurer][:80])

    # ── 2. Build policy summaries for LLM ────────────────────────────────────
    policies_for_llm = []
    for i, (r, sc) in enumerate(zip(results, scorecards)):
        fb = sc.get("formula_breakdown", {})
        policies_for_llm.append({
            "index": i,
            "insurer": r.get("insurer", "Unknown"),
            "premium": r.get("premium", "—"),
            "risk_score": r.get("score", "—"),
            "copay": r.get("copay", "—"),
            "room_rent_cap": r.get("caps", "—"),
            "restoration": r.get("restore", "—"),
            "per": fb.get("per"),          # Premium Efficiency Ratio — higher = better
            "crp": fb.get("crp"),          # Compound Rejection Probability — lower = better
            "ev": fb.get("ev"),            # Expected Value — higher = better
            "cas": fb.get("cas"),          # Coverage Adequacy Score
            "oop_5yr": sc.get("oop_5yr_formatted", "—"),
            "red_flags": (sc.get("red_flags") or [])[:3],
            "strengths": (sc.get("strengths") or [])[:3],
            "web_context": web_data.get(r.get("insurer", ""), ""),
        })

    # ── 3. LLM comparative analysis ───────────────────────────────────────────
    prompt = f"""You are an expert Indian health insurance analyst helping a customer
choose the best policy from the options below.

POLICIES (JSON):
{json.dumps(policies_for_llm, indent=2)}

TASK:
Analyse all {len(policies_for_llm)} policies together and return one JSON object.

The JSON must have a single key "policies" whose value is an array of objects —
one per policy — in the SAME ORDER as the input, each with:
  "index"                 : integer (0-based, matching input index)
  "recommended"           : boolean — true for EXACTLY ONE policy (the best overall)
  "recommendation_reasons": list of exactly 3 strings, each ≤ 15 words.
                            For the recommended policy: explain WHY it wins.
                            For others: mention their main strength AND main weakness.
  "web_insight"           : string — one sentence summarising claim settlement ratio
                            or reputation from web_context; empty string if no data.

RECOMMENDATION CRITERIA (in priority order):
1. PER (Premium Efficiency Ratio) — higher is better value-for-money
2. Risk score — lower is better
3. CRP (rejection probability) — lower is better
4. Co-pay — 0% is ideal
5. Room rent cap — "No Limit" is best
6. Web reputation / claim settlement ratio

Return ONLY the JSON object. No markdown, no explanation outside the JSON.
"""

    try:
        llm_raw = generate_json(prompt)
        # generate_json always returns a dict; unwrap the "policies" key
        if isinstance(llm_raw, dict) and "policies" in llm_raw:
            llm_items = llm_raw["policies"]
        elif isinstance(llm_raw, list):
            llm_items = llm_raw
        else:
            raise ValueError(f"Unexpected LLM shape: {type(llm_raw)}")

        llm_by_index = {item["index"]: item for item in llm_items if isinstance(item, dict)}

    except Exception as exc:
        logger.warning("LLM enrichment failed, falling back to formula ranking. Reason: %s", exc)
        # Graceful fallback: use formula recommendation + strengths as reasons
        for i, r in enumerate(results):
            sc = scorecards[i]
            strengths = (sc.get("strengths") or [])[:3] or ["Formula-based recommendation"]
            r["recommendation_reasons"] = strengths
            r["web_insight"] = web_data.get(r.get("insurer", ""), "")
        return results

    # ── 4. Merge LLM output back into results ─────────────────────────────────
    # If the LLM flagged a recommended policy, honour it; otherwise keep formula's
    llm_has_recommendation = any(
        item.get("recommended") for item in llm_by_index.values()
    )

    for i, r in enumerate(results):
        llm = llm_by_index.get(i, {})
        r["recommendation_reasons"] = llm.get("recommendation_reasons", [])[:3]
        r["web_insight"] = llm.get("web_insight", web_data.get(r.get("insurer", ""), ""))
        if llm_has_recommendation:
            r["recommended"] = bool(llm.get("recommended", False))

    return results
