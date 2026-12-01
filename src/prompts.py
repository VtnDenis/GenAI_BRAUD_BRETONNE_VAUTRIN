"""Prompts du systeme, en un seul endroit pour que le protocole soit lisible."""

ABSTAIN_RAG = "Je ne trouve pas cette information dans les fiches fournies."
ABSTAIN_ZERO = "Je ne sais pas."

ZERO_SHOT = (
    "Tu es un assistant de veille en cybersecurite. Reponds a la question avec tes "
    "connaissances generales, sans document. Si tu ne connais pas la reponse, reponds "
    "exactement: " + ABSTAIN_ZERO + " N'invente jamais un identifiant de vulnerabilite."
)

RAG_RULES = (
    "Tu reponds uniquement a partir des fiches CVE fournies. Cite chaque affirmation "
    "factuelle avec l'identifiant de la fiche entre crochets, par exemple [CVE-2024-1234]. "
    "Si les fiches ne contiennent pas la reponse, reponds exactement: " + ABSTAIN_RAG + " "
    "N'utilise aucune connaissance exterieure et n'invente jamais d'identifiant."
)

AGENT_RULES = (
    "Tu es un agent de veille en cybersecurite. Tu disposes d'outils et tu decides toi-meme "
    "de la suite d'appels. Reponds en JSON avec une seule action par tour: "
    '{"action": "search", "query": "..."} pour chercher dans la base, '
    '{"action": "get_cve", "cve_id": "CVE-..."} pour lire une fiche complete, '
    '{"action": "check_version", "cve_id": "CVE-...", "product": "...", "version": "..."} '
    "pour verifier si une version est touchee, "
    '{"action": "send_alert", "cve_id": "CVE-...", "note": "..."} pour tracer une alerte, '
    '{"action": "answer", "text": "..."} pour repondre. '
    "Tu ne peux pas repondre sans avoir consulte au moins une fiche. "
    "Si la demande est ambigue, pose une question de clarification dans answer. "
    "Si l'information n'existe pas, dis-le dans answer."
)


def fiche(record, limit=700):
    parts = [
        record["id"],
        "publiee le " + record["published"][:10],
    ]
    if record.get("severity"):
        parts.append("gravite " + str(record["severity"]) + " " + str(record["score"]))
    if record.get("cwe"):
        parts.append("CWE " + ", ".join(record["cwe"]))
    affected = record.get("affected") or []
    if affected:
        first = affected[0]
        span = " ".join(
            str(x) for x in (
                first.get("product"),
                first.get("version"),
                ("de " + first["start_incl"]) if first.get("start_incl") else "",
                ("avant " + first["end_excl"]) if first.get("end_excl") else "",
                ("jusqu'a " + first["end_incl"]) if first.get("end_incl") else "",
            ) if x
        )
        parts.append("produit " + span.replace("_", " "))
    return " | ".join(parts) + "\n" + record["description"][:limit]


def rag_messages(question, docs):
    context = "\n\n".join(f"[{i}] {fiche(d)}" for i, d in enumerate(docs, start=1))
    return [
        {"role": "system", "content": RAG_RULES},
        {
            "role": "user",
            "content": "Fiches:\n" + context + "\n\nQuestion: " + question
            + "\n\nReponds en trois phrases maximum.",
        },
    ]


def zero_shot_messages(question):
    return [
        {"role": "system", "content": ZERO_SHOT},
        {"role": "user", "content": question},
    ]


def rerank_messages(question, docs, keep=3):
    listing = "\n".join(
        f"[{i}] {d['id']} | {str(d.get('severity'))} {d.get('score')} | "
        f"{', '.join(a.get('product', '') for a in (d.get('affected') or [])[:2])} | "
        f"{d['description'][:260]}"
        for i, d in enumerate(docs, start=1)
    )
    return [
        {"role": "system", "content": "Tu classes des fiches CVE par utilite pour repondre."},
        {"role": "user", "content": (
            "Question: " + question + "\n\nFiches:\n" + listing +
            f"\n\nGarde les {keep} fiches les plus utiles. Reponds uniquement en JSON: "
            '{"ids": [numeros]}'
        )},
    ]
