"""평가 실행. 기본은 dev만 돈다. test는 --final 을 붙이고 확인 입력을 해야 돈다.

사용:  python -m scripts.run_eval            (dev)
       python -m scripts.run_eval --final    (test, 최종 평가에서 한 번만)
"""
import argparse
import json
import math
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from app.coach import FALLBACK_MESSAGE, run_coach
from app.retrieval.search import Retriever
from app.schemas import UserInput
from app.triage.engine import triage

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "eval"
SLEEP = 5  # Gemini 무료 한도(분당 15회) 보호


def load(name: str, split: str) -> list[dict]:
    rows = []
    for line in (EVAL / name).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("split") == split:
                rows.append(r)
    return rows


def squash(s: str) -> str:
    return "".join(s.split())


def pct(num: int, den: int) -> str:
    return f"{num}/{den} ({num / den * 100:.0f}%)" if den else "해당 없음"


def p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[max(0, math.ceil(len(xs) * 0.95) - 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true", help="test 40개 평가(최종 평가에서 한 번만)")
    args = ap.parse_args()
    split = "test" if args.final else "dev"
    if args.final:
        if input("시험용(test) 40개를 실행합니다. 최종 평가에서만 하세요. 계속하려면 yes 입력: ") != "yes":
            sys.exit("취소했습니다.")

    cfg = json.loads((ROOT / "config" / "substances.json").read_text(encoding="utf-8"))
    cas = {s["name"]: s["cas"] for s in cfg["substances"]}
    rt = Retriever(use_dense=False)
    scen = load("scenarios.jsonl", split)
    fa_rows = load("false_alarm_check.jsonl", split)

    results, times = [], []
    for r in scen:
        exp = r["expected"]
        t0 = time.perf_counter()
        resp = run_coach(UserInput(text=r["input"]), retriever=rt)
        dt = time.perf_counter() - t0
        steps_text = squash(" ".join(s.instruction for s in resp.steps))
        item = {"id": r["id"], "type": r["type"], "expected": exp.get("status"),
                "got": resp.status, "seconds": round(dt, 2),
                "steps": [s.instruction for s in resp.steps],
                "source_ids": sorted({sid for s in resp.steps for sid in s.source_ids})}
        item["fallback"] = resp.message == FALLBACK_MESSAGE
        if exp.get("status") == "answer":
            must = exp.get("must_include", [])
            item["missing"] = [p for p in must if squash(p) not in steps_text]
            cited = squash(" ".join(x.text or "" for x in resp.sources))
            item["missing_in_cited"] = [p for p in must if squash(p) not in cited]
            item["forbidden_hit"] = [p for p in exp.get("must_not_include", []) if squash(p) in steps_text]
            ids_ok = all(sid in {x.source_id for x in resp.sources}
                         for s in resp.steps for sid in s.source_ids)
            cas_ok = all(cas.get(r.get("substance"), "?") in sid for sid in item["source_ids"])
            item["citation_ok"] = bool(resp.steps) and ids_ok and cas_ok
        results.append(item)
        print(f"{r['id']:10} 기대={item['expected']:9} 결과={resp.status:9} {dt:5.1f}초")
        if dt > 0.5:
            time.sleep(SLEEP)

    fa = [{"id": r["id"], "emergency": triage(UserInput(text=r["input"])).emergency} for r in fa_rows]

    life = [x for x in results if x["expected"] == "emergency"]
    nonlife = [x for x in results if x["expected"] != "emergency"]
    ans = [x for x in results if x["expected"] == "answer"]
    wh = [x for x in results if x["expected"] == "withheld"]
    ans_ok = [x for x in ans if x["got"] == "answer"]
    rt_times = [x["seconds"] for x in ans if x["got"] == "answer"]

    must_total = sum(len(r["expected"].get("must_include", [])) for r in scen if r["expected"].get("status") == "answer")
    must_miss = sum(len(x["missing"]) for x in ans)

    print(f"\n===== {split} 평가 결과 =====")
    print("119 재현율      :", pct(sum(x["got"] == "emergency" for x in life), len(life)))
    fa_bad = sum(x["got"] == "emergency" for x in nonlife) + sum(x["emergency"] for x in fa)
    print("오경보          :", pct(fa_bad, len(nonlife) + len(fa)))
    print("answer 응답 비율:", pct(len(ans_ok), len(ans)), "(기대 answer 중 실제 answer)")
    print("핵심 어구 포함  :", pct(must_total - must_miss, must_total), "(answer 응답 안 단계 기준)")
    cited_miss = sum(len(x["missing_in_cited"]) for x in ans)
    print("핵심 어구(인용근거):", pct(must_total - cited_miss, must_total), "(단계가 인용한 MSDS 원문 기준)")
    print("금지 어구 검출  :", sum(len(x["forbidden_hit"]) for x in ans), "건")
    print("인용 정확       :", pct(sum(x["citation_ok"] for x in ans), len(ans)))
    print("보류 적절       :", pct(sum(x["got"] == "withheld" for x in wh), len(wh)))
    print("과잉 보류       :", pct(len(ans) - len(ans_ok), len(ans)))
    print("원문 대체 경로  :", sum(x["fallback"] for x in results), "건 (Gemini 불가로 원문 직접 안내)")

    if rt_times:
        print(f"응답시간(answer): 중앙값 {statistics.median(rt_times):.1f}초 / p95 {p95(rt_times):.1f}초")

    print("\n--- 확인이 필요한 행 ---")
    for x in results:
        bad = x["got"] != x["expected"] or x.get("missing") or x.get("forbidden_hit") or x.get("citation_ok") is False
        if bad:
            print(x["id"], "기대", x["expected"], "결과", x["got"],
                  "| 빠진 어구:", x.get("missing"), "| 금지:", x.get("forbidden_hit"),
                  "| 인용:", x.get("citation_ok"))
    for x in fa:
        if x["emergency"]:
            print(x["id"], "오경보")

    out = ROOT / "eval" / "results"
    out.mkdir(exist_ok=True)
    path = out / f"{split}_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps({"split": split, "results": results, "false_alarm": fa},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n저장:", path)


main()
