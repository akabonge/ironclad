"""
Ingest Ironclad Home Services data files into ChromaDB.
Run once before starting the server (handled automatically by Procfile).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.rag.embedder import get_collection

DATA_DIR = Path(__file__).parent.parent / "data"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100


def chunk_text(text: str, source: str) -> list[dict]:
    chunks = []
    start = 0
    idx = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        # Try to break at paragraph boundary
        if end < len(text):
            para_break = text.rfind("\n\n", start, end)
            if para_break > start + 200:
                end = para_break
        chunk = text[start:end].strip()
        if chunk:
            chunks.append({
                "id": f"{source}_{idx}",
                "text": chunk,
                "source": source,
            })
            idx += 1
        start = end - CHUNK_OVERLAP if end < len(text) else end
    return chunks


def main():
    collection = get_collection()
    existing = set(collection.get()["ids"]) if collection.count() > 0 else set()

    md_files = list(DATA_DIR.glob("*.md"))
    if not md_files:
        print("No data files found in data/")
        return

    new_docs, new_ids, new_metas = [], [], []
    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        for chunk in chunk_text(text, md_file.stem):
            if chunk["id"] not in existing:
                new_docs.append(chunk["text"])
                new_ids.append(chunk["id"])
                new_metas.append({"source": chunk["source"]})

    if new_docs:
        collection.add(documents=new_docs, ids=new_ids, metadatas=new_metas)
        print(f"Ingested {len(new_docs)} new chunks from {len(md_files)} file(s).")
    else:
        print(f"All {len(md_files)} file(s) already ingested. Nothing new to add.")


if __name__ == "__main__":
    main()
