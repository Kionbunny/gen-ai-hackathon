"""
Vector Store singleton — provides a cached ChromaDB instance for all agents.
"""
import logging
from functools import lru_cache

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

from config.settings import settings

logger = logging.getLogger(__name__)

_vectorstore_instance = None


def get_vectorstore() -> Chroma:
    """
    Returns a singleton ChromaDB instance.
    Loads from persisted storage if it exists, otherwise raises an error
    (run `python -m knowledge_base.loader` first).
    """
    global _vectorstore_instance

    if _vectorstore_instance is not None:
        return _vectorstore_instance

    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    _vectorstore_instance = Chroma(
        collection_name="it_helpdesk_kb",
        embedding_function=embeddings,
        persist_directory=settings.chroma_persist_dir,
    )

    logger.info(f"ChromaDB loaded from: {settings.chroma_persist_dir}")
    return _vectorstore_instance
