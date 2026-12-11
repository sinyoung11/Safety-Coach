import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .coach import run_coach
from .logging_utils import log_event
from .schemas import CoachResponse, TriageResult, UserInput
from .triage.engine import RULES_VERSION, triage as run_triage

app = FastAPI(title="안전사고 초기대응코치")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "risk_rules_version": RULES_VERSION}


@app.post("/triage", response_model=TriageResult)
def triage(inp: UserInput):
    t0 = time.perf_counter()
    result = run_triage(inp)
    log_event("/triage", "emergency" if result.emergency else "normal",
              result.reasons, (time.perf_counter() - t0) * 1000, inp.text)
    return result


@app.post("/coach", response_model=CoachResponse)
def coach(inp: UserInput):
    t0 = time.perf_counter()
    result = run_coach(inp)
    log_event("/coach", result.status, [], (time.perf_counter() - t0) * 1000, inp.text)
    return result

