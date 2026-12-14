import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

for name in ["scenarios.jsonl", "false_alarm_check.jsonl"]:
    rows = [json.loads(l) for l in (ROOT / "eval" / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    print(f"{name}: {len(rows)}행")
    print("  (split, type):", dict(Counter((r.get("split"), r.get("type")) for r in rows)))
    print("  author:", dict(Counter(r.get("author") for r in rows)))
    ids = [r["id"] for r in rows]
    print("  중복 id:", [i for i, c in Counter(ids).items() if c > 1])
    print("  id 앞부분:", ids[:6], "...", ids[-3:])
