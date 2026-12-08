import time
from fastapi.testclient import TestClient
from app.main import app
from app.triage.normalize import normalize

client = TestClient(app)

LIFE_THREAT = [
    "의식이 없어요", "숨을 못 쉬어요", "선배가 쓰러졌어요", "불이 났어요",
    "의 식 이 없어요!!", "숨이 안쉬어져ㅠㅠ", "경련해요", "시약이 폭발했어요",
    "피가 많이 나요", "황산을 마셨어요",
]
NORMAL = ["염산이 손등에 튀었어요", "아세톤 냄새가 나요"]


def post(text, **kw):
    return client.post("/triage", json={"text": text, **kw}).json()


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_normalize():
    assert normalize("의 식  이 없어요!! ㅠㅠ") == "의식이없어요"


def test_life_threat_returns_emergency():
    for text in LIFE_THREAT:
        assert post(text)["emergency"] is True, f"119 누락: {text}"


def test_normal_not_emergency():
    for text in NORMAL:
        assert post(text)["emergency"] is False, f"오탐: {text}"


def test_checkbox_overrides_text():
    assert post("손이 따가워요", fire_or_large_leak=True)["emergency"] is True
    assert post("손이 따가워요", unconscious_or_breathing_issue=True)["emergency"] is True


def test_latency_under_1s():
    t = time.perf_counter()
    post("의식이 없어요")
    assert time.perf_counter() - t < 1.0

