import json
import re

from app.coach import run_coach
from app.retrieval.search import Retriever
from app.schemas import UserInput

RT = Retriever(use_dense=False)


def fake_llm(calls):
    def llm(system, user):
        calls.append(1)
        ids = re.findall(r"^\[(.+?)\]", user, flags=re.M)[:2]
        return json.dumps({"steps": [{"text": "안내", "source_ids": [i]} for i in ids]},
                          ensure_ascii=False)
    return llm


def test_answer_has_sources():
    calls = []
    r = run_coach(UserInput(text="아세톤이 눈에 튀었어요"), retriever=RT, llm=fake_llm(calls))
    assert r.status == "answer" and r.steps
    ids = {s.source_id for s in r.sources}
    assert all(s.source_ids and set(s.source_ids) <= ids for s in r.steps)
    assert all(s.doc_name and s.revised_date and s.text for s in r.sources)


def test_unknown_substance_withheld_without_llm():
    calls = []
    r = run_coach(UserInput(text="라벨 없는 병 액체가 튀었어요"), retriever=RT, llm=fake_llm(calls))
    assert r.status == "withheld" and calls == []


def test_hallucinated_source_id_withheld():
    def bad(system, user):
        return json.dumps({"steps": [{"text": "씻으세요", "source_ids": ["ZZZ-99"]}]})
    r = run_coach(UserInput(text="아세톤이 눈에 튀었어요"), retriever=RT, llm=bad)
    assert r.status == "withheld" and r.steps == []


def test_emergency_skips_llm():
    calls = []
    r = run_coach(UserInput(text="염산이 튀었어요", unconscious_or_breathing_issue=True),
                  retriever=RT, llm=fake_llm(calls))
    assert r.status == "emergency" and calls == []


def test_no_retriever_withheld():
    assert run_coach(UserInput(text="아세톤이 눈에 튀었어요")).status == "withheld"


def test_multiple_substances_asks_to_choose():
    calls = []
    r = run_coach(UserInput(text="염산이랑 질산이 튀었어요"), retriever=RT, llm=fake_llm(calls))
    assert r.status == "withheld" and len(r.candidates) <= 3 and calls == []
