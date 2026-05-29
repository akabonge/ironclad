"""
ChromaDB collection setup and embedding for Ironclad Home Services.
"""
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from app.config import get_settings

_collection = None


def get_collection():
    global _collection
    if _collection is not None:
        return _collection

    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.chroma_persist_path)
    embedding_fn = SentenceTransformerEmbeddingFunction(
        model_name=settings.embedding_model
    )
    _collection = client.get_or_create_collection(
        name=settings.chroma_collection_name,
        embedding_function=embedding_fn,
    )
    return _collection
