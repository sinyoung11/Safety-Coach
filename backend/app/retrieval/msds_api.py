"""KOSHA 물질안전보건자료 OpenAPI 클라이언트 (공공데이터포털 15157612, 응답 XML)"""
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")

BASE = "https://apis.data.go.kr/B552468/msdschem1"
SEARCH_BY_CAS = 1   # searchCnd: 국문명 0, CAS 1, UN 2, KE 3, EN 4


class MsdsApiError(RuntimeError):
    pass


def _get(op: str, **params) -> str:
    key = os.getenv("MSDS_SERVICE_KEY")
    if not key:
        raise MsdsApiError(".env에 MSDS_SERVICE_KEY가 없습니다")
    r = httpx.get(f"{BASE}/{op}", params={"serviceKey": key, **params}, timeout=30)
    if r.status_code != 200:
        raise MsdsApiError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.text


def parse_items(xml_text: str) -> list[dict]:
    """래퍼 태그 구조와 상관없이, chemId 또는 msdsItemNameKor를 자식으로 가진
    요소를 레코드(dict)로 뽑는다. 문서 순서를 유지한다."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise MsdsApiError(f"XML 파싱 실패: {e}; 응답 앞부분: {xml_text[:300]!r}")
    for el in root.iter():
        if el.tag in ("errMsg", "returnAuthMsg", "returnReasonCode") and (el.text or "").strip():
            raise MsdsApiError(f"API 오류 응답: {xml_text[:400]}")
    items = []
    for el in root.iter():
        tags = {c.tag for c in el}
        if "chemId" in tags or "msdsItemNameKor" in tags:
            items.append({c.tag: (c.text or "").strip() for c in el})
    return items


def search_by_cas(cas: str) -> tuple[str, list[dict]]:
    xml = _get("getChemList001", searchWrd=cas, searchCnd=SEARCH_BY_CAS, numOfRows=50, pageNo=1)
    rows = [r for r in parse_items(xml) if r.get("casNo", "").replace(" ", "") == cas]
    for r in rows:
        r["chemId"] = r["chemId"].zfill(6)
    return xml, rows


def pick_best(rows: list[dict]) -> dict:
    """공개(openYn=Y)를 우선하고, 그중 최종 갱신일이 가장 최근인 것."""
    if not rows:
        raise MsdsApiError("CAS가 일치하는 물질이 없습니다")
    open_rows = [r for r in rows if r.get("openYn", "Y") == "Y"] or rows
    return max(open_rows, key=lambda r: r.get("lastDate", ""))


def fetch_first_aid(chem_id: str) -> str:
    return _get("getChemDetail041", chemId=chem_id)
