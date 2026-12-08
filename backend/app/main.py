from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .schemas import TriageResult, UserInput
from .triage.engine import RULES_VERSION, triage as run_triage

app = FastAPI(title="안전사고 초기대응코치")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "risk_rules_version": RULES_VERSION}


@app.post("/triage", response_model=TriageResult)
def triage(inp: UserInput):
    return run_triage(inp)

