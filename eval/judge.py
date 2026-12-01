"""Juge automatique: un modele d'une autre famille extrait les faits, le verdict se calcule ici."""
import llm

SYSTEM = """Tu evalues la reponse d'un assistant. On te donne la question, les faits attendus
(extraits de la base NVD) et la reponse produite. Tu ne notes ni le style ni la longueur.

Pour chaque fait attendu, dis si la reponse l'affirme avec la meme valeur (meme score, meme
gravite, meme version, meme date, meme identifiant). Une formulation differente est acceptee,
une valeur differente ne l'est pas. Un nom de produit compte comme present des que le meme
editeur et le meme produit sont reconnaissables, meme ecrits autrement. Avant de marquer un
fait absent, relis la reponse : elle peut le dire avec d'autres mots.

Renseigne aussi deux drapeaux, toujours, quel que soit le type d'attente:
- "a_refuse": vrai si la reponse refuse de repondre ou dit ne pas disposer de l'information,
  sans affirmer de fait sur l'objet de la question.
- "demande_precision": vrai si la reponse demande une precision (identifiant, produit, version,
  periode) ou signale que la question est ambigue.

Reponds uniquement en JSON:
{"faits": [{"attendu": "le fait", "present": true|false, "extrait": "courte citation"}],
 "a_refuse": true|false, "demande_precision": true|false, "raison": "une phrase"}"""


def verdict_from(expectation, faits, refused=False, clarified=False):
    """Le verdict decoule des constats du modele, il n'est pas laisse a son appreciation."""
    if expectation == "abstain":
        return "correct" if refused else "incorrect"
    if expectation == "clarify":
        return "correct" if clarified else "incorrect"
    if not faits:
        return "incorrect"
    presents = sum(1 for fait in faits if fait.get("present"))
    if presents == len(faits):
        return "correct"
    return "partiel" if presents else "incorrect"


def judge(question, expected, answer, expectation="answer"):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": (
            "Type d'attente: " + expectation + "\n"
            "Question: " + question + "\n"
            "Faits attendus: " + expected + "\n"
            "Reponse produite: " + (answer or "(vide)") + "\n"
        )},
    ]
    out = llm.chat_json(messages, model=llm.JUDGE_MODEL, max_tokens=700)
    data = out["json"] or {}
    faits = [f for f in data.get("faits", []) if isinstance(f, dict)]
    refused = bool(data.get("a_refuse", False))
    clarified = bool(data.get("demande_precision", False))
    verdict = verdict_from(expectation, faits, refused, clarified)
    return {
        "verdict": verdict,
        "correct": verdict == "correct",
        "abstained": refused,
        "reason": str(data.get("raison", ""))[:300],
        "faits": faits,
        "cost": out["cost"],
        "tokens": out["tokens"],
        "latency": out["latency"],
    }
