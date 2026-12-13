import pytest

from app.retrieval.ingest_api import chunks_from_xml, route_of
from app.retrieval.msds_api import MsdsApiError, parse_items, pick_best

LIST_XML = """<response><header><resultCode>00</resultCode></header><body><items>
<item><casNo>7647-01-0</casNo><chemId>000123</chemId><chemNameKor>염산</chemNameKor>
<lastDate>2025-11-25 00:00:00</lastDate><openYn>Y</openYn></item>
<item><casNo>7647-01-0</casNo><chemId>000999</chemId><chemNameKor>염산 35%</chemNameKor>
<lastDate>2024-01-01</lastDate><openYn>Y</openYn></item></items></body></response>"""

DETAIL_XML = """<response><body><items>
<item><lev>1</lev><msdsItemNameKor>가.눈에 들어갔을 때</msdsItemNameKor><ordrIdx>1</ordrIdx>
<itemDetail>몇 분간 물로 조심해서 씻으시오. 계속 씻으시오.</itemDetail></item>
<item><lev>1</lev><msdsItemNameKor>나.피부에 접촉했을 때</msdsItemNameKor><ordrIdx>2</ordrIdx>
<itemDetail>오염된 의류를 즉시 벗으시오. 피부를 물로 씻으시오.</itemDetail></item>
<item><lev>2</lev><msdsItemNameKor>세부</msdsItemNameKor><ordrIdx>3</ordrIdx>
<itemDetail>&lt;br&gt;긴급 의료조치를 받으시오.</itemDetail></item>
<item><lev>1</lev><msdsItemNameKor>다.흡입했을 때</msdsItemNameKor><ordrIdx>4</ordrIdx>
<itemDetail>신선한 공기로 옮기시오.</itemDetail></item>
<item><lev>1</lev><msdsItemNameKor>라.먹었을 때</msdsItemNameKor><ordrIdx>5</ordrIdx>
<itemDetail>토하게 하지 마시오.</itemDetail></item>
<item><lev>1</lev><msdsItemNameKor>마.기타 의사의 주의사항</msdsItemNameKor><ordrIdx>6</ordrIdx>
<itemDetail>증상에 따라 치료하시오.</itemDetail></item></items></body></response>"""


def test_parse_list_and_pick_best():
    rows = parse_items(LIST_XML)
    assert len(rows) == 2 and rows[0]["chemId"] == "000123"
    assert pick_best(rows)["chemId"] == "000123"      # 갱신일이 더 최근


def test_route_of():
    assert route_of("가.눈에 들어갔을 때")[1][0] == "eye"
    assert route_of("마.기타 의사의 주의사항") == (True, None)
    assert route_of("세부") == (False, None)


def test_chunks_from_xml():
    cs = chunks_from_xml(DETAIL_XML, "염산", "7647-01-0", "2025-11-25")
    by = {}
    for c in cs:
        by.setdefault(c["route"], []).append(c["text"])
    assert set(by) == {"eye", "skin", "inhalation", "ingestion"}   # 의사 주의사항 제외
    assert "긴급 의료조치를 받으시오." in by["skin"]                 # 하위 항목은 직전 경로에 귀속
    assert cs[0]["source_id"] == "msds-7647-01-0-eye-01"
    assert all("<" not in c["text"] for c in cs)


def test_error_response_raises():
    with pytest.raises(MsdsApiError):
        parse_items("<OpenAPI_ServiceResponse><cmmMsgHeader><errMsg>SERVICE ERROR</errMsg>"
                    "<returnAuthMsg>SERVICE_KEY_IS_NOT_REGISTERED_ERROR</returnAuthMsg>"
                    "</cmmMsgHeader></OpenAPI_ServiceResponse>")


def test_pipe_separated_sentences():
    xml = ("<r><item><lev>1</lev><msdsItemNameKor>나.피부에 접촉했을 때</msdsItemNameKor>"
           "<itemDetail>오염된 의류를 벗으시오.|긴급 의료조치를 받으시오|오염지역을 격리하시오</itemDetail></item></r>")
    cs = chunks_from_xml(xml, "염산", "7647-01-0", "2025-11-25")
    assert [c["text"] for c in cs] == ["오염된 의류를 벗으시오.", "긴급 의료조치를 받으시오.",
                                        "오염지역을 격리하시오."]


from app.retrieval.ingest_api import is_conditional


def test_conditional_flag():
    assert is_conditional("액화가스에 접촉한 경우 미지근한 물로 녹이시오.")
    assert is_conditional("호흡하지 않는 경우 인공호흡을 실시하시오.")
    assert not is_conditional("피부를 물로 씻으시오.")
    xml = ("<r><item><lev>1</lev><msdsItemNameKor>나.피부에 접촉했을 때</msdsItemNameKor>"
           "<itemDetail>피부를 물로 씻으시오.|액화가스에 접촉한 경우 녹이시오.</itemDetail></item></r>")
    cs = chunks_from_xml(xml, "염산", "7647-01-0", "2025-11-25")
    assert [c["conditional"] for c in cs] == [False, True]
