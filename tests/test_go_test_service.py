from bot.services import go_test_service


def test_answer_question_correct_increments_score():
    questions = go_test_service._load_questions()
    go_test_service.start_session(user_id=100, questions=questions[:2])

    correct_index = questions[0]["correct"]
    result = go_test_service.answer_question(user_id=100, answer_index=correct_index)

    assert result["is_correct"] is True
    assert result["has_next"] is True
    go_test_service.end_session(100)


def test_answer_question_incorrect_does_not_increment_score():
    questions = go_test_service._load_questions()
    wrong_index = (questions[0]["correct"] + 1) % len(questions[0]["options"])
    go_test_service.start_session(user_id=101, questions=questions[:1])

    result = go_test_service.answer_question(user_id=101, answer_index=wrong_index)

    assert result["is_correct"] is False
    assert result["has_next"] is False
    go_test_service.end_session(101)


async def test_fresh_user_gets_unique_questions_not_review(db):
    questions, is_review = await go_test_service.get_daily_questions(user_id=200, count=3)
    assert is_review is False
    ids = [q["id"] for q in questions]
    assert len(ids) == len(set(ids))


async def test_repeats_avoided_until_pool_exhausted(db):
    total_questions = len(go_test_service._load_questions())
    seen: set[int] = set()
    is_review = False

    for _ in range(15):
        questions, is_review = await go_test_service.get_daily_questions(user_id=201, count=3)
        ids = [q["id"] for q in questions]
        if not is_review:
            # no id should repeat while there are still unseen questions left
            assert not (seen & set(ids)), "question repeated before the pool was exhausted"
        seen.update(ids)
        if is_review:
            break

    assert is_review is True
    assert seen == {q["id"] for q in go_test_service._load_questions()}
