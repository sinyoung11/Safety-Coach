from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

# 생명 위협 샘플 (나중에 eval/에서 불러오도록 확장)
LIFE_THREAT = ["의식이 없어요", "숨을 못 쉬어요"]

def test_life_threat_returns_emergency():
    for text in LIFE_THREAT:
        r = client.post("/triage", json={"text": text}).json()
        assert r["emergency"] is True, f"119 누락: {text}"
