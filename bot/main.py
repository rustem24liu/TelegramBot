import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ConversationHandler,
)

from bot.config import settings
from bot.storage.database import init_db
from bot.services.scheduler_service import setup_scheduler

from bot.handlers.start import start, help_command, menu_callback
from bot.handlers.news import send_news
from bot.handlers.leetcode import send_leetcode_task, leetcode_callback
from bot.handlers.go_test import start_go_test, go_test_callback
from bot.handlers.progress import stats_command
from bot.handlers.settings import (
    settings_command,
    settings_callback,
    receive_time_input,
    cancel,
    WAITING_TIME,
)
from bot.handlers.admin import (
    admin_command,
    admin_stats_callback,
    admin_cancel,
    start_add_leetcode,
    lc_receive_title,
    lc_receive_difficulty,
    lc_receive_topic,
    lc_receive_description,
    lc_receive_examples,
    lc_receive_hint,
    lc_receive_solution,
    start_add_go,
    go_receive_topic,
    go_receive_question,
    go_receive_options,
    go_receive_correct,
    go_receive_explanation,
    LC_TITLE,
    LC_DIFFICULTY,
    LC_TOPIC,
    LC_DESCRIPTION,
    LC_EXAMPLES,
    LC_HINT,
    LC_SOLUTION,
    GO_TOPIC,
    GO_QUESTION,
    GO_OPTIONS,
    GO_CORRECT,
    GO_EXPLANATION,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(app: Application) -> None:
    await init_db()
    logger.info("Database initialized")

    scheduler = setup_scheduler(app.bot)
    scheduler.start()
    logger.info(
        f"Scheduler started | News: {settings.NEWS_TIME} | "
        f"LeetCode: {settings.LEETCODE_TIME} | Go: {settings.GO_TEST_TIME} | "
        f"TZ: {settings.TIMEZONE}"
    )


def main() -> None:
    app = (
        Application.builder()
        .token(settings.BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    settings_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(settings_callback, pattern="^set_(news|lc|go)_time$")],
        states={
            WAITING_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_time_input)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
    )

    admin_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_add_leetcode, pattern="^admin_add_leetcode$"),
            CallbackQueryHandler(start_add_go, pattern="^admin_add_go$"),
        ],
        states={
            LC_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, lc_receive_title)],
            LC_DIFFICULTY: [CallbackQueryHandler(lc_receive_difficulty, pattern="^admin_lc_diff:")],
            LC_TOPIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, lc_receive_topic)],
            LC_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, lc_receive_description)],
            LC_EXAMPLES: [MessageHandler(filters.TEXT & ~filters.COMMAND, lc_receive_examples)],
            LC_HINT: [MessageHandler(filters.TEXT & ~filters.COMMAND, lc_receive_hint)],
            LC_SOLUTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, lc_receive_solution)],
            GO_TOPIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, go_receive_topic)],
            GO_QUESTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, go_receive_question)],
            GO_OPTIONS: [MessageHandler(filters.TEXT & ~filters.COMMAND, go_receive_options)],
            GO_CORRECT: [CallbackQueryHandler(go_receive_correct, pattern="^admin_go_correct:")],
            GO_EXPLANATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, go_receive_explanation)],
        },
        fallbacks=[CommandHandler("cancel", admin_cancel)],
        per_message=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("news", send_news))
    app.add_handler(CommandHandler("leetcode", send_leetcode_task))
    app.add_handler(CommandHandler("gotest", start_go_test))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("settings", settings_command))
    app.add_handler(CommandHandler("admin", admin_command))

    app.add_handler(settings_conv)
    app.add_handler(admin_conv)

    app.add_handler(CallbackQueryHandler(menu_callback, pattern="^menu_"))
    app.add_handler(CallbackQueryHandler(leetcode_callback, pattern="^lc_"))
    app.add_handler(CallbackQueryHandler(go_test_callback, pattern="^go_answer:"))
    app.add_handler(CallbackQueryHandler(admin_stats_callback, pattern="^admin_stats$"))

    logger.info("Bot started, polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
