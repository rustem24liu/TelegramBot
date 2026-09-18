import aiosqlite
from datetime import datetime, date
from typing import Optional
from bot.config import settings
from bot.storage.models import User, GoTestResult, UserStats

DB_PATH = settings.DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    username    TEXT,
    timezone    TEXT DEFAULT 'Asia/Almaty',
    news_time   TEXT DEFAULT '08:30',
    leetcode_time TEXT DEFAULT '19:00',
    go_test_time  TEXT DEFAULT '20:00',
    is_active   INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS user_stats (
    user_id             INTEGER PRIMARY KEY,
    streak_days         INTEGER DEFAULT 0,
    last_activity_date  TEXT,
    total_leetcode_solved INTEGER DEFAULT 0,
    total_go_questions  INTEGER DEFAULT 0,
    total_go_correct    INTEGER DEFAULT 0,
    xp                  INTEGER DEFAULT 0,
    level               INTEGER DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS leetcode_progress (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER,
    problem_id      INTEGER,
    problem_title   TEXT,
    difficulty      TEXT,
    solved          INTEGER DEFAULT 0,
    time_spent_min  INTEGER,
    solved_at       TEXT,
    sent_at         TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS go_test_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER,
    question_id     INTEGER,
    question_topic  TEXT,
    is_correct      INTEGER DEFAULT 0,
    answered_at     TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS daily_sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    session_date TEXT,
    did_news    INTEGER DEFAULT 0,
    did_leetcode INTEGER DEFAULT 0,
    did_go_test  INTEGER DEFAULT 0,
    UNIQUE(user_id, session_date),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS content_history (
    user_id       INTEGER,
    content_type  TEXT,
    content_id    INTEGER,
    last_sent_at  TEXT,
    PRIMARY KEY (user_id, content_type, content_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
"""


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def upsert_user(user_id: int, username: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)",
            (user_id, username),
        )
        await db.execute(
            "INSERT OR IGNORE INTO user_stats (user_id) VALUES (?)",
            (user_id,),
        )
        await db.commit()


async def get_user(user_id: int) -> Optional[User]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            return User(
                user_id=row["user_id"],
                username=row["username"],
                timezone=row["timezone"],
                news_time=row["news_time"],
                leetcode_time=row["leetcode_time"],
                go_test_time=row["go_test_time"],
                is_active=bool(row["is_active"]),
            )


async def get_all_active_users() -> list[int]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT user_id FROM users WHERE is_active = 1") as cur:
            rows = await cur.fetchall()
            return [r[0] for r in rows]


async def update_user_setting(user_id: int, field: str, value: str) -> None:
    allowed = {"timezone", "news_time", "leetcode_time", "go_test_time"}
    if field not in allowed:
        raise ValueError(f"Unknown field: {field}")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE users SET {field} = ? WHERE user_id = ?", (value, user_id))
        await db.commit()


async def mark_leetcode_solved(
    user_id: int,
    problem_id: int,
    problem_title: str = "",
    difficulty: str = "",
    xp_gain: int = 10,
    time_spent: Optional[int] = None,
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """UPDATE leetcode_progress
               SET solved = 1, time_spent_min = ?, solved_at = datetime('now')
               WHERE user_id = ? AND problem_id = ? AND solved = 0""",
            (time_spent, user_id, problem_id),
        )
        if cursor.rowcount == 0:
            await db.execute(
                """INSERT INTO leetcode_progress
                   (user_id, problem_id, problem_title, difficulty, solved, time_spent_min, solved_at)
                   VALUES (?, ?, ?, ?, 1, ?, datetime('now'))""",
                (user_id, problem_id, problem_title, difficulty, time_spent),
            )
        await db.execute(
            "UPDATE user_stats SET total_leetcode_solved = total_leetcode_solved + 1, xp = xp + ? WHERE user_id = ?",
            (xp_gain, user_id),
        )
        await db.commit()


async def save_go_test_result(result: GoTestResult) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO go_test_results (user_id, question_id, question_topic, is_correct) VALUES (?, ?, ?, ?)",
            (result.user_id, result.question_id, result.question_topic, int(result.is_correct)),
        )
        xp_gain = 5 if result.is_correct else 1
        await db.execute(
            """UPDATE user_stats
               SET total_go_questions = total_go_questions + 1,
                   total_go_correct = total_go_correct + ?,
                   xp = xp + ?
               WHERE user_id = ?""",
            (int(result.is_correct), xp_gain, result.user_id),
        )
        await db.commit()


async def get_user_stats(user_id: int) -> Optional[UserStats]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM user_stats WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            return UserStats(
                user_id=row["user_id"],
                streak_days=row["streak_days"],
                last_activity_date=row["last_activity_date"],
                total_leetcode_solved=row["total_leetcode_solved"],
                total_go_questions=row["total_go_questions"],
                total_go_correct=row["total_go_correct"],
                xp=row["xp"],
                level=row["level"],
            )


async def update_streak(user_id: int) -> int:
    today = date.today().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT last_activity_date, streak_days FROM user_stats WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            if not row:
                return 0

        last = row["last_activity_date"]
        streak = row["streak_days"]

        from datetime import timedelta
        yesterday = (date.today() - timedelta(days=1)).isoformat()

        if last == today:
            return streak
        elif last == yesterday:
            streak += 1
        else:
            streak = 1

        await db.execute(
            "UPDATE user_stats SET streak_days = ?, last_activity_date = ? WHERE user_id = ?",
            (streak, today, user_id),
        )
        await db.commit()
        return streak


async def get_solved_problem_ids(user_id: int) -> list[int]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT DISTINCT problem_id FROM leetcode_progress WHERE user_id = ? AND solved = 1",
            (user_id,),
        ) as cur:
            rows = await cur.fetchall()
            return [r[0] for r in rows]


async def record_content_sent(user_id: int, content_type: str, content_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO content_history (user_id, content_type, content_id, last_sent_at)
               VALUES (?, ?, ?, datetime('now'))
               ON CONFLICT(user_id, content_type, content_id)
               DO UPDATE SET last_sent_at = datetime('now')""",
            (user_id, content_type, content_id),
        )
        await db.commit()


async def get_content_sent_map(user_id: int, content_type: str) -> dict[int, str]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT content_id, last_sent_at FROM content_history WHERE user_id = ? AND content_type = ?",
            (user_id, content_type),
        ) as cur:
            rows = await cur.fetchall()
            return {r[0]: r[1] for r in rows}


async def mark_daily_session(user_id: int, field: str) -> None:
    today = date.today().isoformat()
    allowed = {"did_news", "did_leetcode", "did_go_test"}
    if field not in allowed:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"""INSERT INTO daily_sessions (user_id, session_date, {field})
                VALUES (?, ?, 1)
                ON CONFLICT(user_id, session_date) DO UPDATE SET {field} = 1""",
            (user_id, today),
        )
        await db.commit()
