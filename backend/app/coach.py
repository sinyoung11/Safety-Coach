from .generation.generator import make_answer
from .schemas import CoachResponse, SourceRef, Step, UserInput
from .triage.engine import triage
from .retrieval.normalizer import SubstanceNormalizer

_NORM = SubstanceNormalizer()

EMERGENCY_MESSAGE = "생명이 위험할 수 있습니다. 지금 바로 119에 신고하세요."
PENDING_MESSAGE = ("확인된 근거로 안내할 수 있는 단계를 찾지 못했습니다. "
                   "안전 담당자에게 연락하고 해당 물질의 MSDS를 직접 확인하세요.")
CHOOSE_MESSAGE = "물질을 하나로 정하지 못했습니다. 후보에서 고르거나 '모름'을 선택하세요."
ANSWER_MESSAGE = ("아래는 KOSHA MSDS 응급조치요령에 근거한 초기 안내입니다. "
                  "증상이 있거나 불안하면 안전 담당자나 119에 연락하세요.")
FALLBACK_MESSAGE = ("AI 문장 정리 없이 KOSHA MSDS 응급조치요령 원문을 그대로 보여 드립니다. "
                    "증상이 있거나 불안하면 안전 담당자나 119에 연락하세요.")

TOP_K = 6   # 생성기에 넘기는 근거 개수

MEDICAL_WORDS = ("의료", "진찰", "병원", "의사", "119")


def order_steps(steps: list[dict]) -> list[dict]:
    """의료기관 연락 단계는 항상 마지막으로. 나머지 순서는 그대로 유지(안정 정렬)."""
    return sorted(steps, key=lambda s: any(w in s["text"] for w in MEDICAL_WORDS))


def _query(inp: UserInput) -> str:
    """사용자가 고른 물질·노출 부위를 검색어 앞에 붙인다."""
    return " ".join(x for x in [inp.substance, inp.exposure_part, inp.text] if x)


def _withheld(message: str, candidates: list[str] | None = None) -> CoachResponse:
    return CoachResponse(status="withheld", message=message, candidates=candidates or [])


def run_coach(inp: UserInput, retriever=None, llm=None) -> CoachResponse:
    # 1) 위험 신호 선별: LLM·검색보다 먼저
    if triage(inp).emergency:
        return CoachResponse(status="emergency", message=EMERGENCY_MESSAGE)

    # 2) 검색 준비 안 됐으면 보류
    if retriever is None:
        return _withheld(PENDING_MESSAGE)

    # 3) 물질 특정 → 근거 검색
    res = retriever.search(_query(inp), top_k=TOP_K)
    if res.match.decision == "multiple":
        return _withheld(CHOOSE_MESSAGE, res.match.substances[:3])
    if res.match.decision == "ambiguous":   # 알코올·엽산·리무버: 후보를 보여 준다 (자동 교정 안 함)
        cands: list[str] = []
        for a in res.match.ambiguous:
            for c in _NORM.ambiguous.get(a, []):
                if c not in cands:
                    cands.append(c)
        if cands:
            return _withheld(CHOOSE_MESSAGE, cands[:3])

    if res.match.decision != "ok" or not res.hits:
        return _withheld(PENDING_MESSAGE)

    # 4) 근거를 MSDS 원문 순서로 정렬해 생성기에 전달 (경로 우선순위 → 문서 내 순서)
    rank = {r: i for i, r in enumerate(res.routes)}
    evidence = sorted((h.chunk for h in res.hits),
                      key=lambda c: (rank.get(c["route"], 99), c["order"]))

    # 5) 생성 + 검증. 통과 못 하면 보류
    kwargs = {"llm": llm} if llm else {}
    ans = make_answer(inp.text, evidence, **kwargs)
    if ans["status"] != "ok":
        import logging
        logging.getLogger("uvicorn.error").warning("생성 보류: %s", ans["errors"])
        return _withheld(PENDING_MESSAGE)

    # 6) 응답 조립: 단계 + 출처(문서명·항목·개정일·원문)
    by_id = {c["source_id"]: c for c in evidence}
    ordered = order_steps(ans["steps"])
    steps = [Step(order=i, instruction=s["text"], source_ids=s["source_ids"])
             for i, s in enumerate(ordered, 1)]
    sources, seen = [], set()
    for s in ordered:
        for sid in s["source_ids"]:
            if sid in seen:
                continue
            seen.add(sid)
            c = by_id[sid]
            sources.append(SourceRef(source_id=sid, doc_name=c["doc_name"],
                                     section=c["section"], revised_date=c["revised_date"],
                                     url=c.get("url"), text=c["text"]))
    msg = FALLBACK_MESSAGE if ans.get("fallback") else ANSWER_MESSAGE
    return CoachResponse(status="answer", steps=steps, sources=sources, message=msg)


