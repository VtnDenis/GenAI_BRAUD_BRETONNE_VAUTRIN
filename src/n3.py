"""Niveau 3: reclassement des meilleures fiches par un second modele, puis reponse."""
import llm
import prompts
from n1 import corpus, retrieve

KEEP = 3


def rerank(question, docs):
    out = llm.chat_json(prompts.rerank_messages(question, docs, KEEP), model=llm.JUDGE_MODEL,
                        max_tokens=1200)
    chosen, seen = [], set()
    for number in (out["json"] or {}).get("ids", []):
        try:
            index = int(number) - 1
        except (TypeError, ValueError):
            continue
        if 0 <= index < len(docs) and index not in seen:
            seen.add(index)
            chosen.append(docs[index])
    return (chosen or docs[:KEEP]), out


def answer(question, pool=10):
    docs = retrieve(question, pool)
    kept, rerank_out = rerank(question, docs)
    out = llm.chat(prompts.rag_messages(question, kept), max_tokens=1200)
    out["docs"] = kept
    out["candidates"] = docs
    out["rerank_cost"] = rerank_out["cost"]
    out["rerank_tokens"] = rerank_out["tokens"]
    out["cost"] += rerank_out["cost"]
    out["retrieval"] = {"mode": "hybrid", "k": pool, "kept": len(kept)}
    return out
