import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
f = sorted(glob.glob(str(ROOT / "eval" / "results" / "dev_*.json")))[-1]
res = {x["id"]: x for x in json.load(open(f, encoding="utf-8"))["results"]}
for line in (ROOT / "eval" / "scenarios.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(line)
    if r["split"] == "dev" and r["id"] in ("ans-d01", "ans-d04", "ans-d06", "ans-d07", "var-d03"):
        x = res[r["id"]]
        print(f"\n[{r['id']}] 입력: {r['input']}  / 물질: {r.get('substance')}")
        print("  정답 어구:", r["expected"]["must_include"])
        print("  빠진 어구:", x["missing"])
        for i, s in enumerate(x["steps"], 1):
            print(f"  {i}. {s}")
        print("  근거:", x["source_ids"])
