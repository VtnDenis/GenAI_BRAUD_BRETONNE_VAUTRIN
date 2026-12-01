"""Niveau 1: recherche hybride dans le corpus, puis reponse ancree."""
import llm
import prompts
import rag

_CORPUS = None


def corpus():
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = rag.Corpus()
    return _CORPUS


def retrieve(question, k=5, mode="hybrid"):
    return corpus().search(question, k=k, mode=mode)


def answer(question, k=5, mode="hybrid"):
    docs = retrieve(question, k, mode)
    out = llm.chat(prompts.rag_messages(question, docs), max_tokens=1200)
    out["docs"] = docs
    out["retrieval"] = {"mode": mode, "k": k}
    return out
