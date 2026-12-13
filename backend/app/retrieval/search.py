"""하이브리드 검색: 문자 bigram BM25 + (선택) 임베딩 코사인."""
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from ..triage.normalize import normalize
from .normalizer import SubstanceMatch, SubstanceNormalizer

ROOT = Path(__file__).resolve().parents[3]
CHUNKS_PATH = ROOT / "data" / "index" / "chunks.json"
EMB_PATH = ROOT / "data" / "index" / "embeddings.npy"


def tokens(text: str) -> list[str]:
    t = normalize(text)
    return [t[i:i + 2] for i in range(len(t) - 1)] or ([t] if t else [])


@dataclass
class Hit:
    chunk: dict
    score: float
    bm25: float
    dense: float | None


@dataclass
class SearchResult:
    match: SubstanceMatch
    routes: list[str]
    hits: list[Hit] = field(default_factory=list)

    @property
    def top_score(self) -> float:
        return self.hits[0].score if self.hits else 0.0


class Retriever:
    def __init__(self, chunks_path: Path = CHUNKS_PATH, use_dense: bool | None = None,
                 k1: float = 1.5, b: float = 0.75, alpha: float = 0.5):
        self.chunks = json.loads(Path(chunks_path).read_text(encoding="utf-8"))
        self.norm = SubstanceNormalizer()
        self.k1, self.b, self.alpha = k1, b, alpha
        self.docs = [tokens(f"{c['substance']} {c['route_ko']} {c['text']}") for c in self.chunks]
        self.avgdl = sum(map(len, self.docs)) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.emb = None
        if use_dense is None:
            use_dense = EMB_PATH.exists()
        if use_dense and EMB_PATH.exists():
            import numpy as np
            self.emb = np.load(EMB_PATH)

    def _bm25(self, query: str) -> list[float]:
        q = tokens(query)
        scores = []
        for d in self.docs:
            tf = Counter(d)
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf.get(t, 0) * f * (self.k1 + 1) / (
                        f + self.k1 * (1 - self.b + self.b * len(d) / self.avgdl))
            scores.append(s)
        return scores

    def search(self, text: str, top_k: int = 5, include_ingestion: bool = False,
               include_conditional: bool = False) -> SearchResult:
        match = self.norm.identify(text)
        routes = self.norm.route_hint(text)
        res = SearchResult(match=match, routes=routes)
        if match.decision not in ("ok", "multiple"):
            return res                      # 물질을 못 정하면 검색하지 않는다(보류 대상)

        bm = self._bm25(text)
        mx = max(bm) or 1.0
        dense = None
        if self.emb is not None:
            from .embed import encode_query
            dense = (self.emb @ encode_query(text)).tolist()

        def allowed(c):
            if c["substance"] not in match.substances:
                return False
            if c["route"] == "ingestion" and not include_ingestion:
                return False
            if c.get("conditional") and not include_conditional:
                return False
            return True


        cand = [i for i, c in enumerate(self.chunks) if allowed(c)]
        if routes:
            narrowed = [i for i in cand if self.chunks[i]["route"] in routes]
            cand = narrowed or cand
        hits = []
        for i in cand:
            b = bm[i] / mx
            if dense is not None:
                d = max(dense[i], 0.0)
                score = self.alpha * b + (1 - self.alpha) * d
            else:
                d, score = None, b
            hits.append(Hit(self.chunks[i], score, bm[i], d))
        hits.sort(key=lambda h: (-h.score, h.chunk["route"], h.chunk["order"]))
        res.hits = hits[:top_k]
        return res
