import sys
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FakeGemini:
    """외부 API를 호출하지 않는 대역"""

    result = None

    def summarize(self, prompt):
        return {"status": "success", "result": self.result}


fake = FakeGemini()
stub = types.ModuleType("services.gemini_service")
stub.gemini_service = fake
sys.modules["services.gemini_service"] = stub

from main import app  # noqa: E402

client = TestClient(app)
SECRET = "고객 전화번호 010-0000-0000"
EXPECTED = [{"step": 1, "text": "앱 실행"}, {"step": 2, "text": "메뉴 선택"}]


def summary_with(content):
    return {"summary": {
        "counsel_title": "제목", "category": "로밍", "conclusions": [],
        "topics": [{"topic_title": "주제", "questions": [{
            "question": "질문",
            "answers": [{"answer_summary": "답변", "contents": [content]}],
        }]}],
    }}


@pytest.mark.parametrize("steps", [
    EXPECTED,
    {"1": "앱 실행", "2": "메뉴 선택"},
])
def test_steps_are_returned_as_list(steps):
    fake.result = summary_with({"type": "step", "content": steps})
    body = client.post("/api/summary", json={"date": "2026-01-01", "chat": "상담"}).json()
    answer = body["data"]["summary"]["topics"][0]["questions"][0]["answers"][0]
    assert answer["contents"][0]["content"] == EXPECTED


def test_invalid_request_does_not_expose_input(capsys):
    response = client.post("/api/summary", json={"chat": SECRET})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "date"]
    assert SECRET not in response.text
    assert SECRET not in capsys.readouterr().out


def test_invalid_ai_result_does_not_expose_content(capsys):
    fake.result = summary_with({"type": "step", "content": SECRET})
    response = client.post("/api/summary", json={"date": "2026-01-01", "chat": "상담"})
    assert response.json()["statusCode"] == 500
    assert SECRET not in response.text
    assert SECRET not in capsys.readouterr().out


def test_prompt_examples_use_step_list():
    source = (Path(__file__).resolve().parents[1] / "services/gemini_service.py").read_text(encoding="utf-8")
    assert source.count('{"step": 1, "text": "First step description"}') == 2
