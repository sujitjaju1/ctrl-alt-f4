"""
/start command handler + inline button callbacks for the main menu.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

# State key stored in context.user_data
STATE_KEY = "state"
STATE_AWAITING_PDF = "awaiting_pdf"

_WELCOME = (
    "👋 Welcome to *ClauseWise*!\n\n"
    "I help you decode your insurance policy in seconds — "
    "no jargon, no fine-print surprises.\n\n"
    "What would you like to do?"
)

_DISPUTE_REPLY = (
    "🚧 *Dispute Resolution* is coming soon!\n\n"
    "In the meantime, visit 👉 clausewise.in for updates."
)


def _main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔍 Analyse Policy", callback_data="analyse_policy"),
            InlineKeyboardButton("⚖️ Dispute Resolution", callback_data="dispute_resolution"),
        ]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /start command — show main menu."""
    # Reset any lingering state so the user always gets a clean start
    context.user_data.clear()

    await update.message.reply_text(
        _WELCOME,
        parse_mode="Markdown",
        reply_markup=_main_menu(),
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle inline button presses from the main menu."""
    query = update.callback_query
    await query.answer()  # removes the loading spinner on the button

    if query.data == "dispute_resolution":
        await query.edit_message_text(
            _DISPUTE_REPLY,
            parse_mode="Markdown",
        )

    elif query.data == "analyse_policy":
        context.user_data[STATE_KEY] = STATE_AWAITING_PDF
        await query.edit_message_text(
            "📄 Please send me your *insurance policy PDF* and I'll analyse it for you.",
            parse_mode="Markdown",
        )
