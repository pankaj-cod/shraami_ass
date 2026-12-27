"""Answer questions from kb/*.md, or say we do not know.

Retrieve the 3 closest entries, ask the model which one (if any) answers the question, then
speak that entry word for word. The model never writes a price itself, so it cannot invent one.
"""
import re
from functools import lru_cache
from typing import Optional

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import OllamaEmbeddings

from . import config
from .schemas import FaqChoice
from .understand import chat_model

PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You match a customer's question to FAQ entries of an appliance repair service.
Choose an entry only if it directly answers the exact question. Being on a similar topic is not enough.
If no entry answers it, entry_id is null."""),
    ("human", "Entries:\n[price-inspection-visit] The inspection visit charge is 299 rupees.\n\nQuestion: How much to repair my TV?"),
    ("ai", '{{"reason":"The entry gives the inspection charge, not the price of a repair.","entry_id":null}}'),
    ("human", "Entries:\n[price-inspection-visit] The inspection visit charge is 299 rupees.\n\nQuestion: What is the inspection charge?"),
    ("ai", '{{"reason":"The entry states the inspection charge.","entry_id":"price-inspection-visit"}}'),
    ("human", "Entries:\n{entries}\n\nQuestion: {question}"),
])


def load_entries() -> list[Document]:
    docs = []
    for path in sorted((config.ROOT / "kb").glob("*.md")):
        for block in re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
            entry_id, body = block.split("\n", 1)
            english, hindi = body.strip().split("\nहिंदी: ")
            # nomic-embed-text expects these task prefixes on documents and queries.
            docs.append(Document(page_content=f"search_document: {entry_id.strip()}: {english}",
                                 metadata={"id": entry_id.strip(), "en": english, "hi": hindi, "file": path.name}))
    return docs


@lru_cache(maxsize=1)
def _store() -> InMemoryVectorStore:
    store = InMemoryVectorStore(OllamaEmbeddings(model=config.EMBED_MODEL))
    store.add_documents(load_entries())
    return store


def answer(question: str, language: str) -> tuple[Optional[str], dict]:
    """Return (answer or None, evidence for the log)."""
    hits = _store().similarity_search_with_score(f"search_query: {question}", k=3)
    entries = {d.metadata["id"]: d.metadata for d, _ in hits}
    listing = "\n".join(f"[{i}] {m['en']}" for i, m in entries.items())
    chain = PROMPT | chat_model().with_structured_output(FaqChoice, method="json_schema")
    choice = chain.invoke({"entries": listing, "question": question}, config={"run_name": "judge_faq_match"})
    evidence = {"question": question, "retrieved": [[d.metadata["id"], round(float(s), 3)] for d, s in hits],
                "chosen": choice.entry_id, "why": choice.reason}
    entry = entries.get((choice.entry_id or "").strip("[] "))  # an id we did not retrieve counts as "do not know"
    return (entry[language] if entry else None), evidence
