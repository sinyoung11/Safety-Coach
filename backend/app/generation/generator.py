"""생성기: 검색된 MSDS 근거만으로 단계별 조치를 만든다 (JSON: 단계, 출처 ID)."""
import json
import os
import re
from pathlib import Path
from typing import Callable

from dotenv import load_dotenv

from ..validator.verifier import verify_steps

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")

SYSTEM_PROMPT = """당신은 연구실 화학물질 사고의 초기 대응을 안내하는 도우미입니다.
규칙:
1. 아래 '근거'에 적힌 내용만 사용합니다. 근거에 없는 조치는 절대 쓰지 않습니다.
2. 각 단계는 한 문장, 쉬운 한국어 존댓말로 씁니다. 한글로만 쓰고 한자·일본어는 쓰지 않습니다.
3. 각 단계에는 그 내용을 뒷받침하는 근거의 ID를 source_ids에 넣습니다.
4. 진단, 약물 투여, 중화, 구토 유도 같은 지시는 근거에 없으면 쓰지 않습니다.
5. 먼저 해야 할 순서로 배열합니다: 노출 차단·오염 제거 → 씻기 → 마지막에 의료기관 연락.
6. 같은 내용의 근거가 여러 개면 한 단계로 합치고 source_ids에 모두 적습니다.
7. 사고 직후 조치와 상관없는 내용(예: 다시 사용하기 전 세척)은 쓰지 않습니다.
8. 근거만으로 안내할 수 없으면 steps를 빈 배열로 답합니다.
9. 아래 JSON 형식만 출력합니다.
{"steps": [{"text": "...", "source_ids": ["근거ID"]}]}"""


LLM = Callable[[str, str], str]  # (system, user) -> JSON 문자열


class GenerationError(Exception):
    pass


def call_gemini(system: str, user: str) -> str:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise GenerationError("GEMINI_API_KEY가 설정되지 않음(.env 확인)")
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key)
        resp = client.models.generate_content(
            model=os.getenv("LLM_MODEL", "gemini-2.5-flash"),
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=0,
                response_mime_type="application/json",
            ),
        )
        return resp.text or ""
    except Exception as e:  # 한도 초과, 모델명 오류, 네트워크 오류 등
        raise GenerationError(f"LLM 호출 실패: {e}") from e


def build_user_prompt(question: str, evidence: list[dict]) -> str:
    lines = [f"[{e['source_id']}] {e['text']}" for e in evidence]
    return f"사용자 상황: {question}\n\n근거:\n" + "\n".join(lines)


def parse_steps(raw: str) -> list[dict]:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise GenerationError(f"JSON 파싱 실패: {e}") from e
    steps = data.get("steps") if isinstance(data, dict) else None
    if not isinstance(steps, list):
        raise GenerationError("steps 형식 오류")
    out = []
    for s in steps:
        if not isinstance(s, dict):
            raise GenerationError("step 형식 오류")
        ids = s.get("source_ids") or []
        if isinstance(ids, str):
            ids = [ids]
        out.append({"text": str(s.get("text", "")).strip(),
                    "source_ids": [str(x) for x in ids]})
    return out


def make_answer(question: str, evidence: list[dict], llm: LLM = call_gemini,
                retries: int = 1) -> dict:
    """반환: {"status": "ok"|"withheld", "steps": [...], "errors": [...]}"""
    if not evidence:
        return {"status": "withheld", "steps": [], "errors": ["근거 없음"]}
    errors: list[str] = []
    feedback = ""
    for _ in range(retries + 1):
        try:
            raw = llm(SYSTEM_PROMPT, build_user_prompt(question, evidence) + feedback)
            steps = parse_steps(raw)
        except GenerationError as e:
            errors.append(str(e))
            feedback = f"\n\n이전 답변이 거부되었습니다({e}). JSON 형식을 지켜 다시 답하세요."
            continue
        if not steps:
            return {"status": "withheld", "steps": [],
                    "errors": ["모델이 근거 부족으로 빈 응답"]}
        r = verify_steps(steps, evidence)
        if r.ok:
            return {"status": "ok", "steps": steps, "errors": []}
        errors.extend(r.errors)
        feedback = ("\n\n이전 답변이 다음 이유로 거부되었습니다. 고쳐서 다시 답하세요: "
                    + "; ".join(r.errors))
    return {"status": "withheld", "steps": [], "errors": errors}
