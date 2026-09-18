from telegram import Update
from telegram.ext import ContextTypes
from bot.services.news_service import get_morning_news, send_news_to_chat
from bot.storage.database import upsert_user


async def send_news(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    from_callback: bool = False,
) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)

    reply_fn = update.callback_query.message.reply_text if from_callback else update.message.reply_text
    chat_id = update.effective_chat.id

    await reply_fn("⏳ Жаңалықтар жүктелуде...")

    news = await get_morning_news()
    await send_news_to_chat(context.bot, chat_id, news)
