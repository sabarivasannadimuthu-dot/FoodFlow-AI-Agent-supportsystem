import sys
from rag import retriever

query = " ".join(sys.argv[1:]) or "How long do I have to report a missing item?"
print(f"Mode: {retriever.mode()}\nQuery: {query}\n")
hits = retriever.search(query)
for h in hits:
    print(f"- {h['source']} p.{h['page']} score={h['score']:.2f}\n  {h['text'][:200]!r}\n")
if not hits:
    print("Not available in the policy documents.")
