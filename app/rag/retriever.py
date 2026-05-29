"""
Retrieve relevant chunks from ChromaDB for a given query.
"""
from app.rag.embedder import get_collection
from app.config import get_settings


def retrieve(query: str) -> tuple[str, list[str]]:
    """
    Returns (context_text, source_list).
    context_text is formatted for injection into the system prompt.
    """
    settings = get_settings()
    collection = get_collection()

    if collection.count() == 0:
        return "", []

    results = collection.query(
        query_texts=[query],
        n_results=min(settings.max_retrieved_chunks, collection.count()),
    )

    docs = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    if not docs:
        return "", []

    context_parts = []
    sources = []
    for doc, meta in zip(docs, metadatas):
        source = meta.get("source", "unknown")
        context_parts.append(f"[Source: {source}]\n{doc}")
        if source not in sources:
            sources.append(source)

    return "\n\n---\n\n".join(context_parts), sources
