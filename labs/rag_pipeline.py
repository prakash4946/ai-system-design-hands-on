"""Mini RAG: chunk -> BM25-ish retrieve -> grounded answer or refusal.

Docs: 04-rag-and-vector-search.md; use cases 1 and 6.
Synthetic help-centre corpus. The generator here is extractive (quotes the
top chunk) so groundedness is checkable without an LLM.
Run: python3 labs/rag_pipeline.py
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

DOCS = {
    "password-reset": "To reset your password, open Settings, choose Security, "
                      "then Reset password. A reset link is emailed and expires in 30 minutes.",
    "billing-refund": "Refunds are issued to the original payment method within "
                      "5-10 business days after approval by the billing team.",
    "api-rate-limits": "The API allows 600 requests per minute per key. "
                       "Exceeding the limit returns HTTP 429 with a Retry-After header.",
    "sso-setup": "SAML SSO is configured under Settings, then Authentication. "
                 "You need your identity provider metadata URL and an admin account.",
    "data-export": "Workspace admins can export all data as JSON from Settings, "
                   "then Data. Exports are prepared asynchronously and emailed as a link.",
    "uptime-sla": "The Enterprise plan includes a 99.9 percent uptime SLA with "
                  "service credits for missed targets.",
}

STOP = {"the", "a", "an", "to", "of", "in", "is", "how", "do", "i", "can", "what"}


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


@dataclass
class Chunk:
    doc_id: str
    text: str
    terms: Counter


def chunk_docs(docs: dict[str, str], max_words: int = 40) -> list[Chunk]:
    chunks = []
    for doc_id, text in docs.items():
        words = text.split()
        for i in range(0, len(words), max_words):
            piece = " ".join(words[i:i + max_words])
            chunks.append(Chunk(doc_id, piece, Counter(tokenize(piece))))
    return chunks


class Retriever:
    """BM25 scoring over chunks (keyword half of hybrid search)."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.avg_len = sum(sum(c.terms.values()) for c in chunks) / max(len(chunks), 1)
        df = Counter()
        for c in chunks:
            df.update(c.terms.keys())
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        q_terms = tokenize(query)
        scored = []
        for c in self.chunks:
            length = sum(c.terms.values()) or 1
            score = 0.0
            for t in q_terms:
                tf = c.terms.get(t, 0)
                if tf:
                    score += self.idf.get(t, 0.0) * tf * 2.2 / (
                        tf + 1.2 * (0.25 + 0.75 * length / self.avg_len))
            scored.append((c, score))
        return sorted(scored, key=lambda x: x[1], reverse=True)[:k]


def answer(retriever: Retriever, question: str, threshold: float = 1.0) -> dict:
    hits = retriever.search(question, k=3)
    if not hits or hits[0][1] < threshold:
        return {"answer": "I don't have that in the docs.", "citations": [],
                "refused": True, "top_score": hits[0][1] if hits else 0.0}
    top, score = hits[0]
    return {"answer": top.text, "citations": [top.doc_id], "refused": False,
            "top_score": score}


GOLDEN = [
    ("How do I reset my password?", "password-reset"),
    ("How long do refunds take?", "billing-refund"),
    ("What happens if I exceed the API rate limit?", "api-rate-limits"),
    ("How do I configure SAML SSO?", "sso-setup"),
    ("Can admins export workspace data?", "data-export"),
    ("What uptime SLA does Enterprise include?", "uptime-sla"),
]


def evaluate(retriever: Retriever, k: int = 3) -> float:
    """Retrieval recall@k on the golden set."""
    hits = 0
    for question, expected_doc in GOLDEN:
        docs = [c.doc_id for c, _ in retriever.search(question, k=k)]
        hits += expected_doc in docs
    return hits / len(GOLDEN)


def main() -> None:
    retriever = Retriever(chunk_docs(DOCS))
    print(f"Golden-set retrieval recall@3: {evaluate(retriever):.2f}")
    for question, _ in GOLDEN:
        result = answer(retriever, question)
        print(f"\nQ: {question}\nA: {result['answer']}  [cite: {result['citations']}]")
    off_topic = answer(retriever, "What is the capital of France?")
    print(f"\nQ: What is the capital of France?\nA: {off_topic['answer']} "
          f"(refused={off_topic['refused']}, top_score={off_topic['top_score']:.2f})")


if __name__ == "__main__":
    main()
