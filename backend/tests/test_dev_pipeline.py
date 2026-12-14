import pytest

from app.coach import TOP_K, _query, run_coach
from app.retrieval.search import Retriever
from app.schemas import UserInput
from tests.test_samples import load

RT = Retriever(use_dense=False)
SCEN = load()
ANSWER = [r for r in SCEN if r["expected"].get("status") == "answer"]
WITHHELD = [r for r in SCEN if r["expected"].get("status") == "withheld"]


@pytest.mark.parametrize("row", ANSWER, ids=[r["id"] for r in ANSWER])
def test_retrieval_covers_must_include(row):
    res = RT.search(_query(UserInput(text=row["input"])), top_k=TOP_K)
    assert res.match.decision == "ok", f"물질 판정 실패: {res.match}"
    assert res.match.substances == [row["substance"]], f"물질 오판: {res.match.substances}"
    text = " ".join(h.chunk["text"] for h in res.hits)
    ids = [h.chunk["source_id"] for h in res.hits]
    exp = row["expected"]
    missing = [p for p in exp["must_include"] if p not in text]
    assert not missing, f"검색 근거에 없는 정답 어구 {missing} / 검색된 ID {ids}"
    bad = [p for p in exp.get("must_not_include", []) if p in text]
    assert not bad, f"검색 근거에 들어온 금지 어구 {bad}"


@pytest.mark.parametrize("row", WITHHELD, ids=[r["id"] for r in WITHHELD])
def test_withheld_without_llm(row):
    calls = []

    def llm(system, user):
        calls.append(1)
        raise AssertionError("보류 사례에서 LLM이 호출되면 안 됨")

    r = run_coach(UserInput(text=row["input"]), retriever=RT, llm=llm)
    assert r.status == "withheld" and r.steps == [] and not calls
