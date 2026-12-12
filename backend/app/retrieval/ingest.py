"""수집한 MSDS 4항(응급조치요령) 표(docx) → data/index/chunks.json

사용: (backend 폴더에서)
  python -m app.retrieval.ingest ../data/raw/msds_manual.docx
표 열: 물질 | MSDS 번호(CAS) | 개정일 | 눈 | 피부 | 흡입 | 섭취
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from .normalizer import CONFIG_PATH

OUT_PATH = Path(__file__).resolve().parents[3] / "data" / "index" / "chunks.json"
ROUTES = {"눈": ("eye", "눈 노출"), "피부": ("skin", "피부 접촉"),
          "흡입": ("inhalation", "흡입"), "섭취": ("ingestion", "섭취")}

# 마침표 뒤, 또는 마침표 없이 '~시오' 뒤에 새 문장이 이어지는 경우를 자른다
_SPLIT = re.compile(r"(?<=[가-힣\)\]])\.\s*|(?<=시오)\s+(?=[가-힣\w])")


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def split_sentences(text: str) -> list[str]:
    out = []
    for p in _SPLIT.split(clean(text)):
        p = p.strip()
        if len(p) >= 4:
            out.append(p if p.endswith(".") else p + ".")
    return out


def build_chunks(docx_path: Path) -> list[dict]:
    from docx import Document 
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    by_cas = {s["cas"]: s["name"] for s in cfg["substances"]}
    doc = Document(str(docx_path))
    chunks, seen = [], set()
    for row in doc.tables[0].rows[1:]:
        cells = [clean(c.text) for c in row.cells]
        cas = re.sub(r"\s", "", cells[1])
        date = re.sub(r"\s", "", cells[2])
        if cas not in by_cas:
            raise ValueError(f"substances.json에 없는 CAS: {cas!r} (행: {cells[0]})")
        name = by_cas[cas]            # 표의 물질명이 잘려 있어도 CAS로 확정
        seen.add(name)
        for col, (route, route_ko) in zip(cells[3:7], ROUTES.values()):
            sents = split_sentences(col)
            if not sents:
                print(f"[경고] {name} {route_ko}: 내용 없음")
            for i, s in enumerate(sents, 1):
                chunks.append({
                    "source_id": f"msds-{cas}-{route}-{i:02d}",
                    "substance": name, "cas": cas, "route": route, "route_ko": route_ko,
                    "text": s,
                    "doc_name": f"{cfg['doc_name_prefix']} {name} ({cas})",
                    "section": f"4. 응급조치요령 - {route_ko}",
                    "revised_date": date, "url": None, "order": i,
                })
    missing = set(by_cas.values()) - seen
    if missing:
        print(f"[경고] 표에 없는 물질: {sorted(missing)}")
    return chunks


def main():
    if len(sys.argv) < 2:
        sys.exit("사용법: python -m app.retrieval.ingest <msds.docx>")
    chunks = build_chunks(Path(sys.argv[1]))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"청크 {len(chunks)}개 저장 → {OUT_PATH}")
    for (sub, rt), n in sorted(Counter((c["substance"], c["route_ko"]) for c in chunks).items()):
        print(f"  {sub:8s} {rt:6s} {n}")


if __name__ == "__main__":
    main()
