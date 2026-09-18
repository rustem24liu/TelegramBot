import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot
from telegram.constants import ParseMode

from bot.config import settings
from bot.storage.database import get_all_active_users
from bot.services.news_service import get_morning_news, send_news_to_chat
from bot.services.leetcode_service import SESSION_HEADER as LEETCODE_HEADER, get_daily_problem, format_problem_message
from bot.services.go_test_service import SESSION_HEADER as GO_TEST_HEADER, get_daily_questions, start_session, format_question_message
from bot.storage.database import mark_daily_session, update_streak

logger = logging.getLogger(__name__)


async def send_morning_news(bot: Bot) -> None:
    user_ids = await get_all_active_users()
    if not user_ids:
        return

    news = await get_morning_news()

    for user_id in user_ids:
        try:
            await send_news_to_chat(bot, user_id, news)
            await mark_daily_session(user_id, "did_news")
        except Exception as e:
            logger.warning(f"Failed to send news to {user_id}: {e}")


async def send_daily_leetcode(bot: Bot) -> None:
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    user_ids = await get_all_active_users()
    for user_id in user_ids:
        try:
            problem, is_review = await get_daily_problem(user_id)
            if not problem:
                continue

            await bot.send_message(chat_id=user_id, text=LEETCODE_HEADER, parse_mode=ParseMode.MARKDOWN)

            message = format_problem_message(problem, is_review=is_review)
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✅ Решил!", callback_data=f"lc_solved:{problem['id']}"),
                    InlineKeyboardButton("❌ Не решил", callback_data=f"lc_skip:{problem['id']}"),
                ],
                [
                    InlineKeyboardButton("💡 Подсказка", callback_data=f"lc_hint:{problem['id']}"),
                    InlineKeyboardButton("📖 Решение", callback_data=f"lc_solution:{problem['id']}"),
                ],
            ])

            await bot.send_message(
                chat_id=user_id,
                text=message,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=keyboard,
            )
            await mark_daily_session(user_id, "did_leetcode")
        except Exception as e:
            logger.warning(f"Failed to send leetcode to {user_id}: {e}")


async def send_daily_go_test(bot: Bot) -> None:
    user_ids = await get_all_active_users()
    for user_id in user_ids:
        try:
            await bot.send_message(chat_id=user_id, text=GO_TEST_HEADER, parse_mode=ParseMode.HTML)

            questions, is_review = await get_daily_questions(user_id, count=3)
            start_session(user_id, questions)

            first_q = questions[0]
            message = format_question_message(first_q, 1, len(questions), is_review=is_review)

            from telegram import InlineKeyboardButton, InlineKeyboardMarkup
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton(f"{['A','B','C','D'][i]}) {opt}", callback_data=f"go_answer:{i}")]
                for i, opt in enumerate(first_q["options"])
            ])

            await bot.send_message(
                chat_id=user_id,
                text=message,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard,
            )
            await mark_daily_session(user_id, "did_go_test")
        except Exception as e:
            logger.warning(f"Failed to send go test to {user_id}: {e}")


async def send_streak_reminder(bot: Bot) -> None:
    """Evening reminder if user hasn't been active today."""
    from datetime import date
    import aiosqlite
    from bot.config import settings as cfg

    today = date.today().isoformat()
    user_ids = await get_all_active_users()

    async with aiosqlite.connect(cfg.DB_PATH) as db:
        for user_id in user_ids:
            async with db.execute(
                "SELECT did_leetcode, did_go_test FROM daily_sessions WHERE user_id=? AND session_date=?",
                (user_id, today),
            ) as cur:
                row = await cur.fetchone()
                if not row or (not row[0] and not row[1]):
                    try:
                        await bot.send_message(
                            chat_id=user_id,
                            text=(
                                "⏰ *Не забудь про ежедневные задания!*\n\n"
                                "📚 /leetcode — задача дня\n"
                                "🐹 /gotest — тест по Go\n\n"
                                "_Не прерывай streak!_ 🔥"
                            ),
                            parse_mode=ParseMode.MARKDOWN,
                        )
                    except Exception as e:
                        logger.warning(f"Reminder failed for {user_id}: {e}")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=settings.TIMEZONE)

    news_h, news_m = map(int, settings.NEWS_TIME.split(":"))
    lc_h, lc_m = map(int, settings.LEETCODE_TIME.split(":"))
    go_h, go_m = map(int, settings.GO_TEST_TIME.split(":"))

    scheduler.add_job(
        send_morning_news,
        CronTrigger(hour=news_h, minute=news_m, timezone=settings.TIMEZONE),
        args=[bot],
        id="morning_news",
        replace_existing=True,
    )

    scheduler.add_job(
        send_daily_leetcode,
        CronTrigger(hour=lc_h, minute=lc_m, timezone=settings.TIMEZONE),
        args=[bot],
        id="daily_leetcode",
        replace_existing=True,
    )

    scheduler.add_job(
        send_daily_go_test,
        CronTrigger(hour=go_h, minute=go_m, timezone=settings.TIMEZONE),
        args=[bot],
        id="daily_go_test",
        replace_existing=True,
    )

    # Evening reminder at 21:00
    scheduler.add_job(
        send_streak_reminder,
        CronTrigger(hour=21, minute=0, timezone=settings.TIMEZONE),
        args=[bot],
        id="streak_reminder",
        replace_existing=True,
    )

    return scheduler
