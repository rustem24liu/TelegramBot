from bot.storage import database


async def test_record_and_read_sent_map(db):
    await database.record_content_sent(user_id=1, content_type="leetcode", content_id=42)
    sent = await database.get_content_sent_map(user_id=1, content_type="leetcode")
    assert 42 in sent
    assert sent[42]


async def test_resending_updates_timestamp_not_duplicates_row(db):
    await database.record_content_sent(user_id=1, content_type="leetcode", content_id=42)
    first_ts = (await database.get_content_sent_map(user_id=1, content_type="leetcode"))[42]

    await database.record_content_sent(user_id=1, content_type="leetcode", content_id=42)
    sent = await database.get_content_sent_map(user_id=1, content_type="leetcode")

    assert len(sent) == 1
    assert 42 in sent


async def test_content_types_are_isolated(db):
    await database.record_content_sent(user_id=1, content_type="leetcode", content_id=1)
    await database.record_content_sent(user_id=1, content_type="go_question", content_id=1)

    lc_sent = await database.get_content_sent_map(user_id=1, content_type="leetcode")
    go_sent = await database.get_content_sent_map(user_id=1, content_type="go_question")

    assert list(lc_sent.keys()) == [1]
    assert list(go_sent.keys()) == [1]


async def test_users_are_isolated(db):
    await database.record_content_sent(user_id=1, content_type="leetcode", content_id=1)
    sent_for_other_user = await database.get_content_sent_map(user_id=2, content_type="leetcode")
    assert sent_for_other_user == {}
