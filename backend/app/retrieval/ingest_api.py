"""data/raw/msds_api/ 의 4항 원본(XML) → data/index/chunks.json
사용: (backend 폴더에서)  python -m app.retrieval.ingest_api
"""
import json
import re
from collections import Counter

from .ingest import OUT_PATH, split_sentences
from .msds_api import ROOT, parse_items

RAW = ROOT / "data" / "raw" / "msds_api"
KOSHA_SITE = "https://msds.kosha.or.kr/MSDSInfo/"   # 사이트 루트(개별 문서 주소 아님)

# 항목명(msdsItemNameKor)에 들어 있는 말로 경로를 판별한다. 순서 중요.
ROUTE_KEYS = [("의사", None), ("눈", ("eye", "눈 노출")), ("피부", ("skin", "피부 접촉")),
              ("흡입", ("inhalation", "흡입")), ("먹", ("ingestion", "섭취"))]


def route_of(item_name: str):
    """(매칭 여부, route) — 이름이 어느 경로에도 안 맞으면 (False, None)"""
    n = re.sub(r"\s", "", item_name)
    for key, route in ROUTE_KEYS:
        if key in n:
            return True, route
    return False, None


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()

# 특정 상황에서만 해당하는 문장 → 일반 시약 사고 기본 검색에서 제외
CONDITIONAL_WORDS = ["액화가스", "액화 가스", "뜨거운 물질", "동상",
                     "화상의 경우", "호흡하지 않는", "호흡이 힘들"]


def is_conditional(text: str) -> bool:
    return any(w in text for w in CONDITIONAL_WORDS)


def chunks_from_xml(xml_text: str, name: str, cas: str, date: str) -> list[dict]:
    chunks, counters, current = [], Counter(), None
    for it in parse_items(xml_text):
        matched, route = route_of(it.get("msdsItemNameKor", ""))
        if matched:
            current = route                  # None이면 '의사의 주의사항' → 이후 항목 제외
        detail = strip_tags(it.get("itemDetail", ""))
        if not current or not detail:
            continue
        r, r_ko = current
        # API는 문장 여러 개를 '|'로 이어 붙여 준다 → '|' 기준으로 먼저 나눈 뒤 문장 분리
        sents = [s for part in detail.split("|") for s in split_sentences(part)]
        for s in sents:
            counters[r] += 1
            chunks.append({
                "source_id": f"msds-{cas}-{r}-{counters[r]:02d}",
                "substance": name, "cas": cas, "route": r, "route_ko": r_ko, "text": s,
                "doc_name": f"KOSHA MSDS {name} ({cas})",
                "section": f"4. 응급조치요령 - {r_ko}",
                "revised_date": date, "url": KOSHA_SITE, "order": counters[r],
                "conditional": is_conditional(s),
            })
    return chunks



def main():
    meta = json.loads((RAW / "meta.json").read_text(encoding="utf-8"))
    chunks = []
    for cas, m in meta.items():
        xml = (RAW / f"{cas}_04.xml").read_text(encoding="utf-8")
        cs = chunks_from_xml(xml, m["name"], cas, m["lastDate"])
        if not cs:
            print(f"[경고] {m['name']}: 청크 0개 (응답 구조 확인 필요)")
        chunks += cs
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if OUT_PATH.exists():                       # docx 기반 결과는 비교용으로 보관
        OUT_PATH.replace(OUT_PATH.with_name("chunks_docx.json"))
    OUT_PATH.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"청크 {len(chunks)}개 저장 → {OUT_PATH}")
    for (sub, rt), n in sorted(Counter((c["substance"], c["route_ko"]) for c in chunks).items()):
        print(f"  {sub:8s} {rt:6s} {n}")


if __name__ == "__main__":
    main()
