"""
Converts the ClauseWise engine scorecard into a concise Telegram message.

The engine returns a rich dict (score, risk_level, red_flags, strengths,
policy_summary, …).  We surface only the most actionable 6 lines so the
message is readable on mobile.
"""

RISK_EMOJI = {
    "Low":    "🟢",
    "Medium": "🟡",
    "High":   "🔴",
}


def format_analysis(data: dict) -> str:
    summary = data.get("policy_summary", {})

    # ── Basic fields ──────────────────────────────────────────────────────────
    insurer      = summary.get("carrier") or summary.get("policy_name") or "Unknown insurer"
    risk_level   = data.get("risk_level", "—")
    score        = data.get("score", "—")
    risk_emoji   = RISK_EMOJI.get(risk_level, "⚪")

    # Sum insured
    sum_insured  = summary.get("sum_insured")
    si_str       = f"₹{int(sum_insured):,}" if sum_insured else "Not found"

    # Waiting period (extractor key varies; fall back gracefully)
    waiting      = (
        summary.get("waiting_period_months")
        or summary.get("waiting_period")
        or "—"
    )
    if isinstance(waiting, (int, float)):
        waiting  = f"{int(waiting)} months"

    # Top red flag (most important risk)
    red_flags    = data.get("red_flags") or []
    top_flag     = red_flags[0] if red_flags else "None detected"

    # Top strength
    strengths    = data.get("strengths") or []
    top_strength = strengths[0] if strengths else "None detected"

    # ── Build message (≤6 meaningful lines + header) ─────────────────────────
    lines = [
        f"*ClauseWise Policy Analysis* {risk_emoji}",
        f"",
        f"🏢 *Insurer:* {insurer}",
        f"💰 *Sum Insured:* {si_str}",
        f"⏳ *Waiting Period:* {waiting}",
        f"⚠️ *Top Risk:* {top_flag}",
        f"✅ *Strength:* {top_strength}",
        f"📊 *Risk Level:* {risk_level}  |  *Score:* {score}/100",
    ]

    return "\n".join(lines)
