# 안전사고 초기대응코치

대학 연구실 사고 시 규칙 기반 119 분기와 근거 기반 초기 조치 안내를 제공하는 웹 서비스.

## 실행 방법
1. 클론: `git clone https://github.com/sinyoung11/Safety-Coach.git` 후 `cd Safety-Coach`
2. 가상환경: `python -m venv .venv` 후 `.venv\Scripts\activate`
3. 설치: `python -m pip install -r backend/requirements.txt`
4. 환경변수: `.env.example`을 `.env`로 복사하고 키를 입력
5. 실행: `cd backend` 후 `uvicorn app.main:app --reload`

확인: http://127.0.0.1:8000/health, 테스트는 `backend`에서 `pytest`

## 폴더
- `backend/` 서버, `frontend/` 화면, `config/` 설정·규칙, `eval/` 평가셋, `docs/` 결정 기록
