"""Niveau 0: le modele repond seul, sans corpus ni outil."""
import llm
import prompts


def answer(question):
    out = llm.chat(prompts.zero_shot_messages(question), max_tokens=1200)
    out["docs"] = []
    return out
