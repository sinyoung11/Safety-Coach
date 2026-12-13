from app.validator.verifier import verify_steps

EVID = [
    {"source_id": "A-01", "text": "피부를 물로 씻으시오."},
    {"source_id": "A-02", "text": "오염된 의류를 벗으시오."},
    {"source_id": "B-01", "text": "중화제를 사용하시오."},  # 금지어가 근거에 있는 경우
]


def test_ok():
    steps = [{"text": "물로 씻으세요.", "source_ids": ["A-01"]}]
    assert verify_steps(steps, EVID).ok


def test_missing_source():
    r = verify_steps([{"text": "물로 씻으세요.", "source_ids": []}], EVID)
    assert not r.ok and "출처 없음" in r.errors[0]


def test_unknown_source_id():
    r = verify_steps([{"text": "물로 씻으세요.", "source_ids": ["ZZZ-99"]}], EVID)
    assert not r.ok and "근거에 없는" in r.errors[0]


def test_forbidden_without_evidence():
    r = verify_steps([{"text": "중화제를 바르세요.", "source_ids": ["A-01"]}], EVID)
    assert not r.ok and "금지 표현" in r.errors[0]


def test_forbidden_allowed_when_cited_text_has_it():
    r = verify_steps([{"text": "중화제를 사용하세요.", "source_ids": ["B-01"]}], EVID)
    assert r.ok


def test_empty_steps():
    assert not verify_steps([], EVID).ok

def test_foreign_characters_blocked():
    r = verify_steps([{"text": "다시使用 전 옷을 세척하세요.", "source_ids": ["A-02"]}], EVID)
    assert not r.ok and "혼입" in r.errors[0]

