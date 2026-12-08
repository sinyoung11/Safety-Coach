import json
import logging
from pathlib import Path

from ..schemas import TriageResult, UserInput
from .normalize import normalize

logger = logging.getLogger(__name__)

# backend/app/triage/engine.py -> parents[3] = 레포 루트
RULES_PATH = Path(__file__).resolve().parents[3] / "config" / "risk_rules.json"

# 규칙 파일을 못 읽을 때를 대비한 최소 안전망 (이 경우 119 안내가 누락되지 않게 함)
FALLBACK_RULES = [
    {"id": "FALLBACK", "category": "의식·호흡", "action": "119",
     "keywords": ["의식", "쓰러", "숨", "호흡", "불", "화재", "폭발", "경련", "출혈"]}
]


def load_rules(path: Path = RULES_PATH) -> tuple[list[dict], str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rules = [
            {**r, "keywords": [normalize(k) for k in r["keywords"] if normalize(k)]}
            for r in data["rules"]
        ]
        if not rules:
            raise ValueError("rules가 비어 있음")
        return rules, data.get("version", "unknown")
    except Exception:
        logger.exception("risk_rules.json 로드 실패 - 안전망 규칙 사용")
        return FALLBACK_RULES, "fallback"


_RULES, RULES_VERSION = load_rules()


def triage(inp: UserInput) -> TriageResult:
    # 사용자가 직접 체크한 위험 신호는 텍스트와 무관하게 119
    reasons: list[str] = []
    if inp.unconscious_or_breathing_issue:
        reasons.append("체크: 의식 없음/호흡 이상")
    if inp.fire_or_large_leak:
        reasons.append("체크: 화재/대량 누출")

    text = normalize(inp.text)
    for rule in _RULES:
        hit = next((k for k in rule["keywords"] if k in text), None)
        if hit:
            reasons.append(f"{rule['id']} {rule['category']}")

    return TriageResult(emergency=bool(reasons), reasons=reasons)
