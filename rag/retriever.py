"""Semantic search with FAISS; keyword search as a free offline fallback."""
import json
import math
import re
from collections import Counter
from functools import lru_cache
import numpy as np
from app import config

MIN_COSINE = 0.30          # below this we say "not available"
MIN_KEYWORD_COVERAGE = 0.6
STOP = set("a an the is are was be to of for in on at and or my i me we you your it this that with "
           "what how when can do does will would if from about please foodflow order orders policy "
           "policies offer get have has there any tell".split())


def _words(text: str) -> list[str]:
    return [w[:6] for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2]


@lru_cache(maxsize=1)
def _load():
    path = config.INDEX_DIR / "chunks.json"
    if not path.exists():
        return [], [], Counter(), None
    chunks = json.loads(path.read_text(encoding="utf-8"))
    bags = [Counter(_words(c["text"])) for c in chunks]
    df = Counter(w for bag in bags for w in bag)
    index, faiss_file = None, config.INDEX_DIR / "policies.faiss"
    if faiss_file.exists() and config.has_openai():
        import faiss
        index = faiss.deserialize_index(np.frombuffer(faiss_file.read_bytes(), dtype="uint8"))
    return chunks, bags, df, index


@lru_cache(maxsize=256)
def _embed(query: str):
    from langchain_openai import OpenAIEmbeddings
    return tuple(OpenAIEmbeddings(model=config.EMBED_MODEL).embed_query(query))


def mode() -> str:
    chunks, _, _, index = _load()
    return "not built" if not chunks else ("FAISS semantic" if index is not None else "keyword")


def search(query: str, k: int = 3) -> list[dict]:
    chunks, bags, df, index = _load()
    if not chunks:
        return []
    vector = None
    if index is not None:
        try:
            vector = np.array([_embed(query)], "float32")
        except Exception:  # API or network problem: fall back to keyword search
            vector = None
    if vector is not None:
        import faiss
        faiss.normalize_L2(vector)
        scores, ids = index.search(vector, k)
        return [{**chunks[i], "score": float(s)} for s, i in zip(scores[0], ids[0])
                if i >= 0 and s >= MIN_COSINE]
    wanted = set(_words(query))
    if not wanted:
        return []
    ranked = []
    for chunk, bag in zip(chunks, bags):
        hit = wanted & bag.keys()
        if len(hit) / len(wanted) >= MIN_KEYWORD_COVERAGE:
            score = sum(math.log(1 + len(chunks) / df[w]) * min(bag[w], 3) for w in hit)
            ranked.append((score, chunk))
    ranked.sort(key=lambda x: -x[0])
    return [{**c, "score": round(s, 2)} for s, c in ranked[:k]]
