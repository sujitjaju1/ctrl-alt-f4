"""
PDF document handler.

Flow:
  1. User must be in STATE_AWAITING_PDF (set by the "Analyse Policy" button).
  2. We validate the upload is a PDF, download it, call the backend, format
     and send the result.
  3. After analysis (success or error) the state is cleared so the bot is
     ready for the next /start without leftover state.
"""

import logging
import httpx

from telegram import Update
from telegram.ext import ContextTypes

from services.backend import analyse_policy
from utils.formatter import format_analysis
from handlers.start import STATE_KEY, STATE_AWAITING_PDF

logger = logging.getLogger(__name__)

# Injected at bot startup (avoids a global import cycle)
_backend_url: str = ""


def set_backend_url(url: str) -> None:
    global _backend_url
    _backend_url = url


# ── Helper ────────────────────────────────────────────────────────────────────

async def _reply(update: Update, text: str) -> None:
    """Send a plain-text reply regardless of whether update came from message or callback."""
    if update.message:
        await update.message.reply_text(text, parse_mode="Markdown")
    elif update.effective_chat:
        await update.get_bot().send_message(
            chat_id=update.effective_chat.id,
            text=text,
            parse_mode="Markdown",
        )


# ── Main handler ──────────────────────────────────────────────────────────────

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Called whenever a user sends a document (file) to the bot.
    Only acts when the user is in STATE_AWAITING_PDF.
    """
    state = context.user_data.get(STATE_KEY)

    # ── Guard: not in the right state ────────────────────────────────────────
    if state != STATE_AWAITING_PDF:
        await update.message.reply_text(
            "Please tap *Analyse Policy* first so I know what to do with this file.",
            parse_mode="Markdown",
        )
        return

    doc = update.message.document

    # ── Guard: must be a PDF ──────────────────────────────────────────────────
    is_pdf = (
        doc.mime_type == "application/pdf"
        or (doc.file_name or "").lower().endswith(".pdf")
    )
    if not is_pdf:
        await update.message.reply_text(
            "⚠️ That doesn't look like a PDF.\n"
            "Please send your policy as a *.pdf* file.",
            parse_mode="Markdown",
        )
        return  # Keep state — let user try again

    # ── Acknowledge receipt ───────────────────────────────────────────────────
    processing_msg = await update.message.reply_text(
        "⏳ Analysing your policy… this usually takes 10–20 seconds."
    )

    try:
        # ── Download ──────────────────────────────────────────────────────────
        tg_file = await doc.get_file()
        pdf_bytes = await tg_file.download_as_bytearray()

        # ── Call backend ──────────────────────────────────────────────────────
        result = await analyse_policy(
            bytes(pdf_bytes),
            doc.file_name or "policy.pdf",
            _backend_url,
        )

        # ── Format & send ──────────────────────────────────────────────────────
        summary = format_analysis(result)
        await processing_msg.edit_text(summary, parse_mode="Markdown")

    except httpx.TimeoutException:
        logger.warning("Backend timed out for user %s", update.effective_user.id)
        await processing_msg.edit_text(
            "⏱️ The analysis server took too long to respond (>30 s).\n"
            "Please try again in a moment."
        )

    except httpx.HTTPStatusError as exc:
        logger.error("Backend HTTP error %s: %s", exc.response.status_code, exc.response.text)
        await processing_msg.edit_text(
            f"❌ The analysis server returned an error ({exc.response.status_code}).\n"
            "Please try again or contact support."
        )

    except httpx.RequestError as exc:
        logger.error("Backend network error: %s", exc)
        await processing_msg.edit_text(
            "❌ Could not reach the analysis server. "
            "Make sure the backend is running and try again."
        )

    except Exception as exc:
        logger.exception("Unexpected error during analysis: %s", exc)
        await processing_msg.edit_text(
            "❌ Something went wrong on our end. Please try again."
        )

    finally:
        # Always clear state — user must tap "Analyse Policy" again for next PDF
        context.user_data.pop(STATE_KEY, None)
