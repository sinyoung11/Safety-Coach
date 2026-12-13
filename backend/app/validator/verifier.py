"""검증기: 생성된 단계가 근거(MSDS 청크)에 묶여 있는지 확인한다.

규칙
1. 모든 단계에 출처 ID가 있어야 한다.
2. 출처 ID는 이번에 검색된 근거 안에 있어야 한다(지어낸 ID 차단).
3. 금지 표현(중화, 구토 유도 등)은 인용한 근거 원문에 있을 때만 허용한다.
"""
import re
from dataclasses import dataclass, field


# 근거 없이 나오면 안 되는 지시. 기획서 06장 검증기 항목 기준.
FORBIDDEN = [
    "중화", "구토를 유도", "구토 유도", "토하게", "토를 유도",
    "해독제", "약을 먹", "연고를 바르", "문질러",
]
MAX_STEPS = 8
FOREIGN = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")   # 일본어 가나·한자


@dataclass
class VerifyResult:
    ok: bool
    errors: list[str] = field(default_factory=list)


def verify_steps(steps: list[dict], evidence: list[dict]) -> VerifyResult:
    """steps: [{"text": str, "source_ids": [str, ...]}], evidence: 검색된 청크 목록."""
    errors: list[str] = []
    if not steps:
        return VerifyResult(False, ["단계가 없음"])
    if len(steps) > MAX_STEPS:
        errors.append(f"단계가 너무 많음({len(steps)}개)")

    by_id = {e["source_id"]: e for e in evidence}
    for i, st in enumerate(steps, 1):
        text = (st.get("text") or "").strip()
        ids = st.get("source_ids") or []
        if not text:
            errors.append(f"{i}단계: 내용 없음")
        if not ids:
            errors.append(f"{i}단계: 출처 없음")
        unknown = [x for x in ids if x not in by_id]
        if unknown:
            errors.append(f"{i}단계: 근거에 없는 출처 ID {unknown}")
        cited = " ".join(by_id[x]["text"] for x in ids if x in by_id)
        if FOREIGN.search(text) and not FOREIGN.search(cited):
            errors.append(f"{i}단계: 한자·외국 문자 혼입")
        for word in FORBIDDEN:
            if word in text and word not in cited:
                errors.append(f"{i}단계: 근거 없는 금지 표현 '{word}'")
    return VerifyResult(not errors, errors)
