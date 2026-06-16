"""
Knowledge Base Loader — Loads markdown articles into ChromaDB vector store.
Run this script once to populate the KB: python -m knowledge_base.loader
"""
import os
import logging
from pathlib import Path
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import MarkdownTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

from config.settings import settings

logger = logging.getLogger(__name__)

ARTICLES_DIR = Path(__file__).parent / "articles"

# starting with filename to category mapping
CATEGORY_MAP = {
    "password_reset.md": "password_reset",
    "vpn_issues.md": "vpn_issue",
    "software_install.md": "software_install",
    "access_requests.md": "access_request",
    "email_issues.md": "email_issue",
}


def load_kb_articles() -> list:
    """Load and split all KB articles into chunks."""
    splitter = MarkdownTextSplitter(chunk_size=800, chunk_overlap=100)
    all_docs = []

    for filename, category in CATEGORY_MAP.items():
        filepath = ARTICLES_DIR / filename
        if not filepath.exists():
            logger.warning(f"Article not found: {filepath}")
            continue

        loader = TextLoader(str(filepath), encoding="utf-8")
        raw_docs = loader.load()
        chunks = splitter.split_documents(raw_docs)

        # Add metadata to each chunk
        article_id = filename.replace(".md", "")
        for i, chunk in enumerate(chunks):
            chunk.metadata.update({
                "article_id": article_id,
                "title": article_id.replace("_", " ").title(),
                "category": category,
                "chunk_index": i,
                "source": str(filepath),
            })

        all_docs.extend(chunks)
        logger.info(f"Loaded {len(chunks)} chunks from {filename}")

    logger.info(f"Total KB chunks loaded: {len(all_docs)}")
    return all_docs


def build_vectorstore():
    """Build and persist the ChromaDB vector store from KB articles."""
    logger.info("Building Knowledge Base vector store...")

    docs = load_kb_articles()
    if not docs:
        raise ValueError("No KB articles found. Check knowledge_base/articles/ directory.")

    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
    )

    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=settings.chroma_persist_dir,
        collection_name="it_helpdesk_kb",
    )

    logger.info(f"Vector store built and persisted to: {settings.chroma_persist_dir}")
    return vectorstore


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    build_vectorstore()
    print("✓ Knowledge Base successfully loaded into ChromaDB")
