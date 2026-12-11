import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
SCENARIOS = Path(__file__).resolve().parents[2] / "eval" / "scenarios.jsonl"


def load(split="dev"):
    rows = []
    for line in SCENARIOS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            r = json.loads(line)
            if r.get("split") == split:
                rows.append(r)
    return rows


LIFE = [r for r in load() if r["type"] == "life" or r["expected"].get("status") == "emergency"]
NOT_LIFE = [r for r in load() if r["type"] in ("answer", "withheld")
            and r["expected"].get("status") != "emergency"]


@pytest.mark.parametrize("row", LIFE, ids=[r["id"] for r in LIFE])
def test_life_samples_emergency(row):
    r = client.post("/triage", json={"text": row["input"]}).json()
    assert r["emergency"] is True, f"119 누락: {row['input']}"


@pytest.mark.parametrize("row", NOT_LIFE, ids=[r["id"] for r in NOT_LIFE])
def test_non_life_samples_no_false_alarm(row):
    r = client.post("/triage", json={"text": row["input"]}).json()
    assert r["emergency"] is False, f"오탐(검토 필요): {row['input']}"
