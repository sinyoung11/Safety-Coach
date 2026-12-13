import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .coach import run_coach
from .logging_utils import log_event
from .retrieval.search import Retriever
from .schemas import CoachResponse, TriageResult, UserInput
from .triage.engine import RULES_VERSION, triage as run_triage

app = FastAPI(title="안전사고 초기대응코치")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

# data/index/chunks.json이 없으면 None (먼저 ingest 실행). 임베딩은 첫 검색 때 로드된다.
try:
    _retriever = Retriever()
except FileNotFoundError:
    _retriever = None


@app.get("/health")
def health():
    return {"status": "ok", "risk_rules_version": RULES_VERSION,
            "retrieval_ready": _retriever is not None,
            "dense": bool(_retriever and _retriever.emb is not None)}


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
    result = run_coach(inp, retriever=_retriever)
    log_event("/coach", result.status, [], (time.perf_counter() - t0) * 1000, inp.text)
    return result


@app.post("/search")   # 개발 확인용. 4일차에 /coach 파이프라인에 붙이면 제거
def search(inp: UserInput):
    if _retriever is None:
        raise HTTPException(503, "chunks.json 없음: python -m app.retrieval.ingest 먼저 실행")
    r = _retriever.search(inp.text, top_k=8)
    return {
        "decision": r.match.decision,
        "substances": r.match.substances,
        "out_of_scope": r.match.out_of_scope,
        "ambiguous": r.match.ambiguous,
        "routes": r.routes,
        "top_score": round(r.top_score, 3),
        "hits": [{"source_id": h.chunk["source_id"], "route": h.chunk["route_ko"],
                  "text": h.chunk["text"], "score": round(h.score, 3),
                  "bm25": round(h.bm25, 2),
                  "dense": None if h.dense is None else round(h.dense, 3)} for h in r.hits],
    }

