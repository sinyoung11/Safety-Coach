import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
chunks = json.loads((ROOT / "data/index/chunks.json").read_text(encoding="utf-8"))
COND = ["액화가스", "액화 가스", "뜨거운 물질", "동상", "화상의 경우", "호흡하지 않는", "호흡이 힘들"]
ROUTES = {"eye": "눈 노출", "skin": "피부 접촉", "inhalation": "흡입"}

out, seen = [], set()
for c in chunks:
    if c["route"] not in ROUTES:
        continue
    key = c["substance"]
    if key not in seen:
        seen.add(key)
        out.append(f"\n## {c['substance']} ({c['cas']}) 개정일 {c['revised_date']}")
    if (key, c["route"]) not in seen:
        seen.add((key, c["route"]))
        out.append(f"### {ROUTES[c['route']]} ({c['route']})")
    mark = "[조건부] " if any(w in c["text"] for w in COND) else ""
    out.append(f"- {c['source_id']} | {mark}{c['text']}")

(ROOT / "eval").mkdir(exist_ok=True)
(ROOT / "eval/msds_원문.md").write_text("\n".join(out), encoding="utf-8")
print("저장:", ROOT / "eval/msds_원문.md")
