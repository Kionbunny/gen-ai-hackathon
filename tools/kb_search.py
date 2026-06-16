"""
Knowledge Base Search Tool — Vector search using ChromaDB + LLM answer generation.
"""
import logging
from typing import Optional

from langchain_core.messages import SystemMessage, HumanMessage

from config.llm import get_llm

logger = logging.getLogger(__name__)


def search_knowledge_base(
    query: str,
    category: Optional[str] = None,
    top_k: int = 3,
) -> list[dict]:
    """
    Search the ChromaDB vector store for relevant KB articles.
    Returns a list of {article_id, title, content, score} dicts.
    """
    try:
        from knowledge_base.vectorstore import get_vectorstore
        vectorstore = get_vectorstore()
        filter_dict = {"category": category} if category else None

        results = vectorstore.similarity_search_with_score(
            query=query,
            k=top_k,
            filter=filter_dict,
        )

        articles = []
        for doc, score in results:
            articles.append({
                "article_id": doc.metadata.get("article_id", "unknown"),
                "title": doc.metadata.get("title", "Untitled"),
                "category": doc.metadata.get("category", "general"),
                "content": doc.page_content,
                "relevance_score": float(score),
            })

        logger.info(f"[KB SEARCH] Found {len(articles)} articles for query: '{query[:50]}'")
        return articles

    except Exception as e:
        logger.error(f"[KB SEARCH] Search failed: {e}")
        return []


def generate_kb_answer(query: str, category: str, kb_content: str) -> str:
    """
    Use the LLM to synthesize a concise, helpful answer from retrieved KB content.
    """
    if not kb_content or kb_content == "No KB articles found.":
        return (
            "I was unable to find a specific solution in our knowledge base for your issue. "
            "A support engineer will assist you shortly."
        )

    llm = get_llm(temperature=0.2)

    prompt = f"""
You are an IT Helpdesk assistant. Using ONLY the knowledge base content below, 
provide a clear, step-by-step answer to the user's issue.

User's Issue: {query}
Category: {category}

Knowledge Base Content:
{kb_content}

Rules:
- Be concise and actionable
- Use numbered steps if there are multiple steps
- If the KB doesn't fully cover the issue, say so honestly
- Do NOT invent solutions not in the KB
- End with: "Let us know if this resolved your issue."
"""

    try:
        response = llm.invoke([
            SystemMessage(content="You are a helpful IT support assistant."),
            HumanMessage(content=prompt),
        ])
        return response.content
    except Exception as e:
        logger.error(f"[KB ANSWER] LLM call failed: {e}")
        return "Please follow the steps in our knowledge base or contact support for assistance."
