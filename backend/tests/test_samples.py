import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
EVAL = Path(__file__).resolve().parents[2] / "eval"


def load(name: str = "scenarios.jsonl", split: str = "dev") -> list[dict]:
    """개발용(dev)만 읽는다. 시험용(test)은 최종 평가 전까지 읽지 않는다."""
    rows = []
    for line in (EVAL / name).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            r = json.loads(line)
            if r.get("split") == split:
                rows.append(r)
    return rows


SCEN = load()
LIFE = [r for r in SCEN if r["expected"].get("status") == "emergency"]
NOT_LIFE = [r for r in SCEN if r["expected"].get("status") != "emergency"]
FALSE_ALARM = load("false_alarm_check.jsonl")


@pytest.mark.parametrize("row", LIFE, ids=[r["id"] for r in LIFE])
def test_life_samples_emergency(row):
    r = client.post("/triage", json={"text": row["input"]}).json()
    assert r["emergency"] is True, f"119 누락: {row['input']}"


@pytest.mark.parametrize("row", NOT_LIFE, ids=[r["id"] for r in NOT_LIFE])
def test_non_life_samples_no_false_alarm(row):
    r = client.post("/triage", json={"text": row["input"]}).json()
    assert r["emergency"] is False, f"오탐(검토 필요): {row['input']}"


@pytest.mark.parametrize("row", FALSE_ALARM, ids=[r["id"] for r in FALSE_ALARM])
def test_false_alarm_check(row):
    r = client.post("/triage", json={"text": row["input"]}).json()
    assert r["emergency"] is False, f"오탐: {row['input']}"
