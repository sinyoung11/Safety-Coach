from fastapi.testclient import TestClient

from app.logging_utils import mask
from app.main import app

client = TestClient(app)


def test_coach_emergency():
    r = client.post("/coach", json={"text": "의식이 없어요"}).json()
    assert r["status"] == "emergency"
    assert r["steps"] == []          # 119 화면에서는 단계 안내를 하지 않음


# def test_coach_withheld_until_retrieval_ready():
#     r = client.post("/coach", json={"text": "염산이 손등에 튀었어요"}).json()
#     assert r["status"] == "withheld"
#     assert r["steps"] == []          # 근거 없는 단계는 절대 나오면 안 됨

def test_coach_withheld_when_retrieval_not_ready(monkeypatch):
    from app import main
    monkeypatch.setattr(main, "_retriever", None)   # 검색 준비 안 된 상태
    r = client.post("/coach", json={"text": "염산이 손등에 튀었어요"}).json()
    assert r["status"] == "withheld"
    assert r["steps"] == []          # 근거 없는 단계는 절대 나오면 안 됨



def test_text_over_500_rejected():
    r = client.post("/coach", json={"text": "가" * 501})
    assert r.status_code == 422


def test_mask():
    m = mask("010-1234-5678 test@ajou.ac.kr 202524219")
    assert "1234" not in m and "ajou" not in m and "202524219" not in m
