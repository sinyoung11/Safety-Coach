"""5종 MSDS를 API로 수집해 data/raw/msds_api/ 에 원본(XML)과 메타를 저장한다.
사용: (backend 폴더에서)  python -m scripts.collect_msds
"""
import json

from app.retrieval.msds_api import (ROOT, fetch_first_aid, parse_items, pick_best,
                                    search_by_cas)

OUT = ROOT / "data" / "raw" / "msds_api"


def main():
    cfg = json.loads((ROOT / "config" / "substances.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for s in cfg["substances"]:
        name, cas = s["name"], s["cas"]
        list_xml, rows = search_by_cas(cas)
        (OUT / f"{cas}_list.xml").write_text(list_xml, encoding="utf-8")
        print(f"\n[{name} {cas}] CAS 일치 후보 {len(rows)}개")
        for r in rows:
            print(f"   chemId={r['chemId']} {r.get('chemNameKor')} 갱신={r.get('lastDate')} 공개={r.get('openYn')}")
        best = pick_best(rows)
        xml = fetch_first_aid(best["chemId"])
        (OUT / f"{cas}_04.xml").write_text(xml, encoding="utf-8")
        n = len(parse_items(xml))
        print(f"   → 선택 chemId={best['chemId']}, 4항 항목 {n}개 저장")
        meta[cas] = {"name": name, "chemId": best["chemId"],
                     "chemNameKor": best.get("chemNameKor"),
                     "lastDate": best.get("lastDate", "")[:10]}
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n저장 위치: {OUT}")


if __name__ == "__main__":
    main()
