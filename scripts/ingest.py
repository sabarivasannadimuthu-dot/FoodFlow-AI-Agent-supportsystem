import argparse
from rag.ingest import build

p = argparse.ArgumentParser()
p.add_argument("--force", action="store_true", help="re-embed everything")
p.add_argument("--keyword-only", action="store_true", help="no API calls")
a = p.parse_args()
print(f"Indexed {build(a.force, a.keyword_only)} chunks.")
