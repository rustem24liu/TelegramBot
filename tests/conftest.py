import os

os.environ.setdefault("BOT_TOKEN", "test-token")
os.environ.setdefault("ADMIN_USER_ID", "1")
os.environ.setdefault("DB_PATH", "data/test_bot.db")

import pytest

from bot.storage import database


@pytest.fixture
async def db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(database, "DB_PATH", db_path)
    await database.init_db()
    return db_path
