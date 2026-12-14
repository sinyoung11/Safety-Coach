import pytest

from app.coach import _query, run_coach
from app.retrieval.search import Retriever
from app.schemas import UserInput

RT = Retriever(use_dense=False)


@pytest.mark.parametrize("text,cand", [
    ("엽산이 손에 튀었어요", "염산"),
    ("알코올이 눈에 튀었어요", "에탄올"),
    ("리무버를 손에 쏟았어요", "아세톤"),
])
def test_ambiguous_returns_candidate_not_answer(text, cand):
    r = run_coach(UserInput(text=text), retriever=RT, llm=None)
    assert r.status == "withheld" and r.candidates == [cand] and r.steps == []


def test_choosing_candidate_resolves_substance():
    inp = UserInput(text="엽산이 손에 튀었어요", substance="염산")
    res = RT.search(_query(inp), top_k=6)
    assert res.match.decision == "ok" and res.match.substances == ["염산"]
