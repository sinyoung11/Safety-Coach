import json

from app.generation.generator import make_answer, parse_steps, GenerationError

EVID = [
    {"source_id": "A-01", "text": "피부를 물로 씻으시오."},
    {"source_id": "A-02", "text": "오염된 의류를 벗으시오."},
]


def fake(*payloads):
    """호출할 때마다 payloads를 순서대로 돌려주는 가짜 LLM. calls로 호출 횟수 확인."""
    calls = []

    def llm(system, user):
        calls.append(user)
        p = payloads[min(len(calls) - 1, len(payloads) - 1)]
        return p if isinstance(p, str) else json.dumps(p, ensure_ascii=False)

    llm.calls = calls
    return llm


GOOD = {"steps": [{"text": "물로 씻으세요.", "source_ids": ["A-01"]},
                  {"text": "오염된 옷을 벗으세요.", "source_ids": ["A-02"]}]}


def test_ok():
    r = make_answer("염산이 튀었어요", EVID, llm=fake(GOOD))
    assert r["status"] == "ok" and len(r["steps"]) == 2


def test_fenced_json_is_parsed():
    raw = "```json\n" + json.dumps(GOOD, ensure_ascii=False) + "\n```"
    assert len(parse_steps(raw)) == 2


def test_unknown_source_id_withheld_after_retry():
    bad = {"steps": [{"text": "물로 씻으세요.", "source_ids": ["ZZZ-99"]}]}
    llm = fake(bad)
    r = make_answer("q", EVID, llm=llm)
    assert r["status"] == "withheld" and len(llm.calls) == 3   # 최초 1회 + 재시도 2회



def test_second_try_succeeds():
    r = make_answer("q", EVID, llm=fake("이건 JSON이 아님", GOOD))
    assert r["status"] == "ok"


def test_invalid_json_withheld():
    r = make_answer("q", EVID, llm=fake("이건 JSON이 아님"))
    assert r["status"] == "withheld" and r["errors"]


def test_empty_steps_withheld():
    r = make_answer("q", EVID, llm=fake({"steps": []}))
    assert r["status"] == "withheld"


def test_no_evidence_does_not_call_llm():
    llm = fake(GOOD)
    r = make_answer("q", [], llm=llm)
    assert r["status"] == "withheld" and llm.calls == []


def test_forbidden_phrase_blocked():
    bad = {"steps": [{"text": "중화제를 뿌리세요.", "source_ids": ["A-01"]}]}
    r = make_answer("q", EVID, llm=fake(bad))
    assert r["status"] == "withheld"


def test_retry_prompt_contains_feedback():
    bad = {"steps": [{"text": "씻으세요", "source_ids": ["ZZZ-99"]}]}
    llm = fake(bad, GOOD)
    r = make_answer("q", EVID, llm=llm)
    assert r["status"] == "ok" and "거부" in llm.calls[1]

def test_reuse_sentence_is_removed():
    import json
    ev = [
        {"source_id": "A-01", "text": "피부를 물로 씻으시오.", "route": "skin", "order": 1},
        {"source_id": "A-02", "text": "다시 사용 전 오염된 의류를 세척하시오.", "route": "skin", "order": 2},
    ]
    out = json.dumps({"steps": [
        {"text": "피부를 물로 씻으시오.", "source_ids": ["A-01"]},
        {"text": "다시 사용 전 오염된 의류를 세척하시오.", "source_ids": ["A-02"]},
    ]}, ensure_ascii=False)
    r = make_answer("q", ev, llm=lambda s, u: out)
    assert r["status"] == "ok"
    assert [s["source_ids"] for s in r["steps"]] == [["A-01"]]

def test_fallback_when_llm_unavailable():
    from app.generation.generator import LLMUnavailable
    ev = [{"source_id": "A-01", "text": "피부를 물로 씻으시오.", "route": "skin", "order": 1}]

    def llm(system, user):
        raise LLMUnavailable("503")

    r = make_answer("q", ev, llm=llm)
    assert r["status"] == "ok" and r.get("fallback") is True
    assert r["steps"][0]["source_ids"] == ["A-01"]

