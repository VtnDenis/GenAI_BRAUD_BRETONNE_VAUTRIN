"""Acces unique au fournisseur de modeles: generation, embeddings, cout mesure.

Le fournisseur expose une API compatible OpenAI. Deux particularites:
1. un en-tete x-opencode-session est obligatoire, sinon la requete est refusee;
2. le cout reel de chaque appel est renvoye dans usage.opencode.list_cost.
"""
import json
import os
import pathlib
import time

from openai import OpenAI

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_env(path=ROOT / ".env"):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env()

BASE_URL = os.getenv("LLM_BASE_URL", "https://opencode.ai/inference/go/openai/v1")
GEN_MODEL = os.getenv("GEN_MODEL", "deepseek-v4.1-flash")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "gpt-6-luna")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
EMBED_DIM = int(os.getenv("EMBED_DIM", "512"))
SESSION = os.getenv("LLM_SESSION", "cve-rag-eval")

_client = None


def client():
    global _client
    if _client is None:
        _client = OpenAI(
            base_url=BASE_URL,
            api_key=os.environ["LLM_API_KEY"],
            default_headers={"x-opencode-session": SESSION, "User-Agent": "cve-rag-eval/1.0"},
            max_retries=4,
        )
    return _client


def cost_of(usage):
    extra = (usage or {}).get("opencode") or {}
    return float(extra.get("list_cost") or 0.0)


def tokens_of(usage):
    extra = (usage or {}).get("opencode") or {}
    t = extra.get("tokens") or {}
    return {
        "input": t.get("input", (usage or {}).get("prompt_tokens", 0)),
        "output": t.get("output", (usage or {}).get("completion_tokens", 0)),
        "reasoning": t.get("reasoning", 0),
    }


def chat(messages, model=None, max_tokens=900, temperature=0.0, effort="low"):
    """Un appel de generation. Renvoie texte, tokens, cout et latence."""
    model = model or GEN_MODEL
    start = time.perf_counter()
    resp = client().chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        reasoning_effort=effort,
    )
    raw = resp.model_dump()
    usage = raw.get("usage") or {}
    text = (resp.choices[0].message.content or "").strip()
    return {
        "text": text,
        "usage": usage,
        "tokens": tokens_of(usage),
        "cost": cost_of(usage),
        "latency": round(time.perf_counter() - start, 3),
        "model": model,
    }


def chat_json(messages, model=None, max_tokens=900, effort="low"):
    """Appel de generation qui doit renvoyer un objet JSON. La temperature reste a 0."""
    out = chat(messages, model=model, max_tokens=max_tokens, effort=effort)
    text = out["text"].strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        text = text[4:] if text.lower().startswith("json") else text
    start, end = text.find("{"), text.rfind("}")
    try:
        out["json"] = json.loads(text[start : end + 1])
    except (ValueError, IndexError):
        out["json"] = None
    return out


def embed(texts, batch=256):
    """Embeddings par lots. Renvoie (vecteurs, cout en dollars)."""
    vectors, cost = [], 0.0
    for i in range(0, len(texts), batch):
        chunk = [t[:4000] or " " for t in texts[i : i + batch]]
        resp = client().embeddings.create(model=EMBED_MODEL, input=chunk, dimensions=EMBED_DIM)
        vectors.extend([d.embedding for d in resp.data])
        cost += cost_of(resp.model_dump().get("usage") or {})
    return vectors, cost