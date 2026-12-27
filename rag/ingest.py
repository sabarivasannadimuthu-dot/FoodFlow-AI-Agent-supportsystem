"""PDF -> chunks -> embeddings -> FAISS. Unchanged files are never re-embedded."""
import hashlib
import json
import sys
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from app import config


def load_chunks(path) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=1400, chunk_overlap=150)
    chunks = []
    for number, page in enumerate(PdfReader(path).pages, 1):
        text = (page.extract_text() or "").strip()
        if "Table of Contents" in text:
            continue
        for piece in splitter.split_text(text):
            chunks.append({"source": path.name, "page": number, "text": piece})
    return chunks


def build(force: bool = False, keyword_only: bool = False) -> int:
    pdfs = sorted(config.POLICY_DIR.glob("*.pdf"))
    if not pdfs:
        sys.exit(f"No PDFs found. Copy the six policy PDFs into {config.POLICY_DIR}")
    config.INDEX_DIR.mkdir(parents=True, exist_ok=True)
    use_vectors = config.has_openai() and not keyword_only
    embedder = None
    if use_vectors:
        from langchain_openai import OpenAIEmbeddings
        embedder = OpenAIEmbeddings(model=config.EMBED_MODEL)
    everything, vectors = [], []
    for pdf in pdfs:
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()[:16]
        chunks = load_chunks(pdf)
        everything += chunks
        if not use_vectors:
            continue
        cache = config.INDEX_DIR / f"{pdf.stem}-{digest}.npy"
        if cache.exists() and not force:
            print(f"cached     {pdf.name}")
        else:
            print(f"embedding  {pdf.name} ({len(chunks)} chunks)")
            np.save(cache, np.array(embedder.embed_documents([c["text"] for c in chunks]), "float32"))
        vectors.append(np.load(cache))
    (config.INDEX_DIR / "chunks.json").write_text(json.dumps(everything), encoding="utf-8")
    faiss_file = config.INDEX_DIR / "policies.faiss"
    if use_vectors:
        import faiss
        matrix = np.vstack(vectors)
        faiss.normalize_L2(matrix)
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        faiss_file.write_bytes(faiss.serialize_index(index).tobytes())
    else:
        faiss_file.unlink(missing_ok=True)
        print("Keyword-only index (no OpenAI key): no embeddings created.")
    return len(everything)
