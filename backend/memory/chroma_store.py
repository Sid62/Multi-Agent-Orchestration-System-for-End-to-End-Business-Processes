"""
Chroma vector store for long-term memory and semantic retrieval.
Stores embeddings of agent outputs and user requests for future context.
Uses sentence-transformers for local embeddings (no API cost).
"""
from pathlib import Path
from typing import Any, Optional

from backend.config import settings
from backend.logging_config import get_logger

logger = get_logger(__name__)

# Lazy init to avoid importing chromadb before use
_chroma_client = None
_collection = None
_embedding_fn = None


def _get_embedding_function():
    """Lazy load sentence-transformers embedding function for Chroma."""
    global _embedding_fn
    if _embedding_fn is None:
        try:
            from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
            _embedding_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        except Exception as e:
            logger.warning("embedding_fn_not_available", error=str(e))
    return _embedding_fn


def _get_client():
    """Lazy singleton Chroma client with optional local embeddings."""
    global _chroma_client, _collection
    if _chroma_client is None:
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
        except ImportError as e:
            logger.warning("chromadb_not_available", error=str(e))
            return None, None
        Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        emb = _get_embedding_function()
        _collection = _chroma_client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"description": "Project37 agent memory"},
            embedding_function=emb,
        )
    return _chroma_client, _collection


def add_memory(
    workflow_id: str,
    agent_name: str,
    content: str,
    metadata: Optional[dict[str, Any]] = None,
) -> None:
    """
    Store a piece of content (e.g., agent output or user request) in Chroma.
    Uses content as both document and id source for idempotency.
    """
    client, coll = _get_client()
    if coll is None:
        return
    try:
        doc_id = f"{workflow_id}_{agent_name}_{hash(content) % 2**32}"
        meta = metadata or {}
        meta["workflow_id"] = workflow_id
        meta["agent"] = agent_name
        coll.add(
            documents=[content],
            ids=[doc_id],
            metadatas=[meta],
        )
        logger.debug("chroma_added", workflow_id=workflow_id, agent=agent_name)
    except Exception as e:
        logger.warning("chroma_add_failed", error=str(e))


def search_memory(query: str, n_results: int = 5) -> list[dict[str, Any]]:
    """
    Semantic search over stored memory. Returns list of {content, metadata, distance}.
    Uses Chroma's default embedding if no custom embedding function is set.
    """
    client, coll = _get_client()
    if coll is None:
        return []
    try:
        results = coll.query(query_texts=[query], n_results=n_results)
        out = []
        if results and results.get("documents") and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                meta = (results.get("metadatas") or [[]])[0]
                meta = meta[i] if i < len(meta) else {}
                dist = (results.get("distances") or [[]])[0]
                dist = dist[i] if i < len(dist) else None
                out.append({"content": doc, "metadata": meta, "distance": dist})
        return out
    except Exception as e:
        logger.warning("chroma_search_failed", error=str(e))
        return []
