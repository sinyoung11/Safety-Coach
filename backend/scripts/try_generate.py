import sys

from app.generation.generator import make_answer
from app.retrieval.search import Retriever


def main():
    q = " ".join(sys.argv[1:]) or "염산이 손등에 튀었어요"
    res = Retriever(use_dense=False).search(q, top_k=6)
    print("물질 판정:", res.match.decision, res.match.substances, "| 경로:", res.routes)
    if not res.hits:
        print("근거 없음 → 보류")
        return
    for h in res.hits:
        print(f"  근거 {h.chunk['source_id']} ({h.score:.2f}) {h.chunk['text'][:40]}")
    ans = make_answer(q, [h.chunk for h in res.hits])
    print("상태:", ans["status"])
    for i, s in enumerate(ans["steps"], 1):
        print(f"{i}. {s['text']}   ← {', '.join(s['source_ids'])}")
    if ans["errors"]:
        print("오류:", ans["errors"])


main()
