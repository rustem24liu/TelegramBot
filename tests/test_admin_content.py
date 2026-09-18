import json

from bot.services import leetcode_service, go_test_service


def test_add_problem_writes_to_file_and_updates_cache(tmp_path, monkeypatch):
    data_path = tmp_path / "leetcode_problems.json"
    data_path.write_text(json.dumps([{"id": 1, "title": "Existing", "difficulty": "Easy",
                                       "topic": "Arrays", "description": "d", "examples": [],
                                       "hint": "h", "solution_idea": "s"}]), encoding="utf-8")

    monkeypatch.setattr(leetcode_service, "DATA_PATH", data_path)
    monkeypatch.setattr(leetcode_service, "_problems", [])

    problem = leetcode_service.add_problem(
        title="New Problem",
        difficulty="Medium",
        topic="Graphs",
        description="desc",
        hint="hint",
        solution_idea="idea",
        examples=["ex1"],
    )

    assert problem["id"] == 2

    on_disk = json.loads(data_path.read_text(encoding="utf-8"))
    assert len(on_disk) == 2
    assert on_disk[1]["title"] == "New Problem"

    # cache updated in-memory without needing a reload
    assert any(p["title"] == "New Problem" for p in leetcode_service._load_problems())


def test_add_question_writes_to_file_and_updates_cache(tmp_path, monkeypatch):
    data_path = tmp_path / "go_questions.json"
    data_path.write_text(json.dumps([{"id": 1, "topic": "syntax", "question": "q",
                                       "options": ["a", "b", "c", "d"], "correct": 0,
                                       "explanation": "e"}]), encoding="utf-8")

    monkeypatch.setattr(go_test_service, "DATA_PATH", data_path)
    monkeypatch.setattr(go_test_service, "_questions", [])

    question = go_test_service.add_question(
        topic="channels",
        question="What does this do?",
        options=["A", "B", "C", "D"],
        correct=2,
        explanation="Because...",
    )

    assert question["id"] == 2

    on_disk = json.loads(data_path.read_text(encoding="utf-8"))
    assert len(on_disk) == 2
    assert on_disk[1]["topic"] == "channels"

    assert any(q["topic"] == "channels" for q in go_test_service._load_questions())
