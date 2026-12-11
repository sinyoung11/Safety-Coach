from .schemas import CoachResponse, UserInput
from .triage.engine import triage

EMERGENCY_MESSAGE = "생명이 위험할 수 있습니다. 지금 바로 119에 신고하세요."
PENDING_MESSAGE = ("확인된 근거로 안내할 수 있는 단계를 찾지 못했습니다. "
                   "안전 담당자에게 연락하고 해당 물질의 MSDS를 직접 확인하세요.")


def run_coach(inp: UserInput) -> CoachResponse:
    t = triage(inp)
    if t.emergency:
        return CoachResponse(status="emergency", message=EMERGENCY_MESSAGE)

    # TODO(3~4일차): 물질 정규화 → 검색 → 생성 → 검증을 여기에 연결
    return CoachResponse(status="withheld", message=PENDING_MESSAGE)
