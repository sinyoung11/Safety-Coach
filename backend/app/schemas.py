from typing import Literal, Optional
from pydantic import BaseModel, Field

class SourceRef(BaseModel):
    source_id: str            # 예: "msds-001-first-aid"
    doc_name: str             # 문서명
    section: str              # 항목명
    revised_date: Optional[str] = None   # 개정일 (없으면 수집일)
    url: Optional[str] = None
    text: Optional[str] = None   

class UserInput(BaseModel):
    text: str = Field(..., max_length=500)         # R01: 500자 이내
    substance: Optional[str] = None
    exposure_part: Optional[str] = None
    unconscious_or_breathing_issue: bool = False
    fire_or_large_leak: bool = False

class Step(BaseModel):
    order: int
    instruction: str
    source_ids: list[str]      # R03: 비어 있으면 안 됨

class TriageResult(BaseModel):
    emergency: bool            # True면 119 화면
    reasons: list[str] = []

class CoachResponse(BaseModel):
    status: Literal["emergency", "answer", "withheld", "error"]
    steps: list[Step] = []
    sources: list[SourceRef] = []
    candidates: list[str] = []   # 물질 후보 최대 3개
    message: Optional[str] = None
