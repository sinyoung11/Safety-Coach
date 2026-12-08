from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .schemas import UserInput, TriageResult

app = FastAPI(title="안전사고 초기대응코치")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/triage", response_model=TriageResult)
def triage(inp: UserInput):
    # TODO: 규칙 기반 선별로 교체 (F1). 지금은 더미.
    return TriageResult(emergency=False, reasons=[])
