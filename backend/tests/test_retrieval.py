from pathlib import Path

import pytest

from app.retrieval.normalizer import SubstanceNormalizer
from app.retrieval.search import CHUNKS_PATH, Retriever

N = SubstanceNormalizer()


@pytest.mark.parametrize("text,expected", [
    ("염산이 손등에 튀었어요", ["염산"]),
    ("HCl 튀었어 ㅠㅠ", ["염산"]),
    ("가성소다 가루가 손에 묻었어요", ["수산화나트륨"]),
    ("NaOH 용액이 튀었어", ["수산화나트륨"]),
    ("아세톤 냄새가 심해요", ["아세톤"]),
    ("에틸알코올이 쏟아졌어요", ["에탄올"]),
    ("질산 눈에 튐", ["질산"]),
])
def test_identify_in_scope(text, expected):
    m = N.identify(text)
    assert m.substances == expected and m.decision == "ok"


def test_out_of_scope():
    assert N.identify("황산이 실험복에 튀었어요").decision == "out_of_scope"
    assert N.identify("메탄올 냄새가 나요").decision == "out_of_scope"


def test_mixed_scope_is_not_answered():
    assert N.identify("염산이랑 황산이 섞였어요").decision == "out_of_scope"


def test_multiple_and_unknown_and_ambiguous():
    assert N.identify("염산과 질산이 튀었어요").decision == "multiple"
    assert N.identify("정체를 모르는 시약이 묻었어요").decision == "unknown"
    assert N.identify("산이 손에 튀었어요").decision == "unknown"
    assert N.identify("알코올이 손에 묻었어요").decision == "ambiguous"


def test_route_hint():
    assert N.route_hint("아세톤이 눈에 튀었어요") == ["eye", "skin"] or "eye" in N.route_hint("아세톤이 눈에 튀었어요")


needs_index = pytest.mark.skipif(not Path(CHUNKS_PATH).exists(),
                                 reason="먼저 python -m app.retrieval.ingest 실행")


@needs_index
def test_search_skin_hcl():
    r = Retriever(use_dense=False).search("염산이 손등에 튀었어요")
    assert r.hits and all(h.chunk["substance"] == "염산" for h in r.hits)
    assert r.hits[0].chunk["route"] == "skin"


@needs_index
def test_search_eye_acetone():
    r = Retriever(use_dense=False).search("아세톤이 눈에 들어갔어요")
    assert r.hits[0].chunk["substance"] == "아세톤" and r.hits[0].chunk["route"] == "eye"


@needs_index
def test_no_search_when_unknown_or_out_of_scope():
    rt = Retriever(use_dense=False)
    assert rt.search("정체를 모르는 시약이 손에 묻었어요").hits == []
    assert rt.search("황산이 튀었어요").hits == []


@needs_index
def test_ingestion_excluded_and_source_fields():
    rt = Retriever(use_dense=False)
    r = rt.search("염산 삼켰어요", top_k=20)
    assert all(h.chunk["route"] != "ingestion" for h in r.hits)
    for c in rt.chunks:
        assert c["source_id"] and c["doc_name"] and c["revised_date"]


def test_conditional_excluded_by_default():
    from app.retrieval.search import Retriever
    rt = Retriever(use_dense=False)
    r = rt.search("염산이 손등에 튀었어요", top_k=30)
    assert r.hits
    assert all(not h.chunk.get("conditional") for h in r.hits)
