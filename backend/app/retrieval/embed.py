"""Qwen3-Embedding 임베딩 (선택). 설치: pip install -r requirements-retrieval.txt
임베딩 생성(청크 변경 시 1회): python -m app.retrieval.embed
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHUNKS = ROOT / "data" / "index" / "chunks.json"
EMB = ROOT / "data" / "index" / "embeddings.npy"
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "Qwen/Qwen3-Embedding-0.6B")

_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def doc_text(c: dict) -> str:
    return f"{c['substance']} {c['route_ko']}: {c['text']}"


def encode_query(q: str):
    m = get_model()
    try:
        return m.encode([q], prompt_name="query", normalize_embeddings=True)[0]
    except Exception:
        return m.encode([q], normalize_embeddings=True)[0]


def main():
    import numpy as np
    chunks = json.loads(CHUNKS.read_text(encoding="utf-8"))
    vecs = get_model().encode([doc_text(c) for c in chunks], normalize_embeddings=True,
                              show_progress_bar=True)
    np.save(EMB, np.asarray(vecs, dtype="float32"))
    print(f"임베딩 {len(chunks)}개 저장 → {EMB} (모델: {MODEL_NAME})")


if __name__ == "__main__":
    main()
