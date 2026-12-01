"""Niveau 2: agent a outils. La boucle est ecrite a la main, sans framework."""
import json

import llm
import prompts
import tools

MAX_STEPS = 8


def _observation(name, result):
    return "Observation de " + name + ": " + json.dumps(result, ensure_ascii=False)[:1400]


def run(question, confirm=None, max_steps=MAX_STEPS):
    messages = [
        {"role": "system", "content": prompts.AGENT_RULES},
        {"role": "user", "content": question},
    ]
    trace, docs, errors = [], [], []
    total = {"cost": 0.0, "latency": 0.0, "tokens": {"input": 0, "output": 0, "reasoning": 0}}

    for _ in range(max_steps):
        out = llm.chat_json(messages, max_tokens=900)
        total["cost"] += out["cost"]
        total["latency"] += out["latency"]
        for key in total["tokens"]:
            total["tokens"][key] += out["tokens"][key]

        decision = out["json"] or {}
        action = decision.get("action")
        if not action:
            errors.append("reponse non JSON: " + out["text"][:160])
            messages.append({"role": "assistant", "content": out["text"][:400]})
            messages.append({"role": "user", "content": "Reponds uniquement en JSON avec une action."})
            continue

        if action == "answer":
            text = str(decision.get("text", "")).strip() or out["text"]
            trace.append({"tool": "answer", "ok": True})
            return {"text": text, "docs": docs, "trace": trace, "errors": errors,
                    "cost": total["cost"], "latency": total["latency"], "tokens": total["tokens"]}

        if action not in tools.TOOLS:
            errors.append("outil inconnu: " + str(action))
            messages.append({"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)})
            messages.append({"role": "user", "content": "Outil inconnu. Outils: " + ", ".join(tools.TOOLS)})
            continue

        args = {k: v for k, v in decision.items() if k not in ("action",)}
        if action in tools.IRREVERSIBLE:
            granted = bool(confirm and confirm(action, args))
            trace.append({"tool": action, "args": args, "ok": granted, "confirmed": granted})
            if not granted:
                messages.append({"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)})
                messages.append({"role": "user", "content": "Action refusee par l'utilisateur, ne la relance pas."})
                continue
        else:
            trace.append({"tool": action, "args": args, "ok": True})

        try:
            result = tools.TOOLS[action](**args)
        except TypeError as exc:
            result = {"erreur": "arguments invalides: " + str(exc)}
            errors.append(str(exc))
        if action == "search" and isinstance(result, list):
            for item in result:
                record = tools.corpus().get(item["id"])
                if record is not None:
                    docs.append(record)
        if action == "get_cve" and isinstance(result, dict) and result.get("id"):
            record = tools.corpus().get(result["id"])
            if record is not None:
                docs.append(record)

        messages.append({"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)})
        messages.append({"role": "user", "content": _observation(action, result)})

    errors.append("budget d'appels epuise")
    return {"text": prompts.ABSTAIN_RAG, "docs": docs, "trace": trace, "errors": errors,
            "cost": total["cost"], "latency": total["latency"], "tokens": total["tokens"]}
