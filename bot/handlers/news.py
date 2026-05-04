from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from bot.services.news_service import get_morning_news, format_news_message
from bot.storage.database import upsert_user


async def send_news(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    from_callback: bool = False,
) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)

    reply_fn = update.callback_query.message.reply_text if from_callback else update.message.reply_text

    await reply_fn("⏳ Загружаю новости...")

    news = await get_morning_news()
    message = format_news_message(news)

    await reply_fn(
        message,
        parse_mode=ParseMode.MARKDOWN,
        disable_web_page_preview=True,
    )
