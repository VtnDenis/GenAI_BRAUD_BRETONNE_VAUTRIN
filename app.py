"""Interface Chainlit: un selecteur de niveau, des etapes d'outils, des sources."""
import asyncio
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "src"))

import chainlit as cl
from chainlit.input_widget import Select

import llm
import n0
import n1
import n2
import n3

LEVELS = ["N0", "N1", "N2", "N3"]
LABELS = {
    "N0": "modele seul, sans document",
    "N1": "recherche hybride + reponse ancree",
    "N2": "agent a outils avec confirmation",
    "N3": "agent + reclassement par un second modele",
}


async def ask_confirmation(action, args):
    """Attend un clic avant toute action irreversible."""
    response = await cl.AskActionMessage(
        content="L'agent demande a executer **" + action + "** avec "
        + json.dumps(args, ensure_ascii=False)
        + ". Cette action est irreversible: une alerte part vers l'astreinte.",
        actions=[
            cl.Action(name="ok", payload={"value": "ok"}, label="Autoriser"),
            cl.Action(name="no", payload={"value": "no"}, label="Refuser"),
        ],
        timeout=120,
    ).send()
    return bool(response and response.get("value") == "ok")


def confirm_from_thread(action, args):
    loop = cl.user_session.get("loop")
    future = asyncio.run_coroutine_threadsafe(ask_confirmation(action, args), loop)
    return future.result(timeout=180)


def sources(docs, title="Fiches consultees"):
    if not docs:
        return None
    lignes = [
        f"- [{i}] **{d['id']}** · {d['severity']} {d['score']} · {d['published'][:10]}"
        for i, d in enumerate(docs, start=1)
    ]
    return "**" + title + "**\n" + "\n".join(lignes)


@cl.on_chat_start
async def start():
    cl.user_session.set("loop", asyncio.get_running_loop())
    settings = await cl.ChatSettings(
        [Select(id="level", label="Niveau du systeme", values=LEVELS, initial_index=1)]
    ).send()
    cl.user_session.set("level", settings["level"])
    await cl.Message(
        content="Assistant de veille CVE. Corpus NVD 2024 et 2025, 76 432 fiches, "
        "deux ans de vulnerabilites publiees. Choisis un niveau, ou change-le a tout moment:",
        actions=[cl.Action(name="level", payload={"level": level}, label=level) for level in LEVELS],
    ).send()


@cl.action_callback("level")
async def on_level(action):
    level = action.payload["level"]
    cl.user_session.set("level", level)
    await cl.Message(content="Niveau actif: **" + level + "**, " + LABELS[level]).send()


@cl.on_settings_update
async def update_settings(settings):
    cl.user_session.set("level", settings["level"])
    await cl.Message(content="Niveau actif: **" + settings["level"] + "**, " + LABELS[settings["level"]]).send()


@cl.on_message
async def on_message(message: cl.Message):
    level = cl.user_session.get("level") or "N1"
    question = message.content
    answer = cl.Message(content="")
    await answer.send()

    if level == "N0":
        out = await cl.make_async(n0.answer)(question)
        await answer.stream_token(out["text"])
    elif level == "N1":
        async with cl.Step(name="Recherche hybride (BM25 + vecteurs, fusion RRF)", type="retrieval") as step:
            out = await cl.make_async(n1.answer)(question, 5)
            step.output = "\n".join(
                f"{i}. {d['id']} — {d['severity']} {d['score']}" for i, d in enumerate(out["docs"], start=1)
            )
        await answer.stream_token(out["text"])
    elif level == "N2":
        async with cl.Step(name="Agent a outils", type="tool") as step:
            out = await cl.make_async(n2.run)(question, confirm=confirm_from_thread)
            step.output = "\n".join(
                f"{t['tool']} {json.dumps(t.get('args', {}), ensure_ascii=False)}" for t in out["trace"]
            )
        await answer.stream_token(out["text"])
    else:
        async with cl.Step(name="Recherche hybride puis reclassement", type="retrieval") as step:
            out = await cl.make_async(n3.answer)(question, 10)
            step.output = "candidats: " + ", ".join(d["id"] for d in out["candidates"]) + "\nretenus: " + ", ".join(
                d["id"] for d in out["docs"]
            )
        await answer.stream_token(out["text"])

    await answer.update()
    fiches = sources(out.get("docs") or [])
    if fiches is not None:
        await cl.Message(content=fiches).send()
    await cl.Message(
        content=f"_{level} · {out['latency']:.1f} s · {out['cost'] * 1e6:.1f} micro-dollars_"
    ).send()
