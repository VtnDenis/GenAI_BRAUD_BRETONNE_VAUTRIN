"""Les outils de l'agent, ecrits a la main: recherche, fiche, plage de versions, alerte."""
import datetime
import json
import pathlib
import re

import prompts
from n1 import corpus

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTBOX = ROOT / "data" / "outbox.jsonl"


def search(query, k=5):
    docs = corpus().search(query, k=k)
    return [
        {
            "id": d["id"],
            "gravite": f"{d['severity']} {d['score']}",
            "produit": ", ".join(a.get("product", "") for a in (d.get("affected") or [])[:2]),
            "extrait": d["description"][:280],
        }
        for d in docs
    ]


def get_cve(cve_id):
    record = corpus().get(cve_id)
    if record is None:
        return {"erreur": "identifiant absent du corpus", "cve_id": cve_id}
    return {
        "id": record["id"],
        "publiee": record["published"][:10],
        "gravite": f"{record['severity']} {record['score']}",
        "cwe": record["cwe"],
        "produits": record["affected"][:6],
        "description": record["description"],
    }


def _key(version):
    parts = []
    for chunk in re.split(r"[._+-]", str(version)):
        match = re.match(r"(\d+)(.*)", chunk)
        if match:
            parts.append((int(match.group(1)), match.group(2)))
    return parts


def check_version(cve_id, product, version):
    record = corpus().get(cve_id)
    if record is None:
        return {"erreur": "identifiant absent du corpus", "cve_id": cve_id}
    target = _key(version)
    for entry in record["affected"]:
        if product and product.lower().replace(" ", "_") not in str(entry.get("product", "")).lower():
            continue
        exact = entry.get("version") not in (None, "*", "-")
        if exact and _key(entry["version"]) == target:
            return {"affectee": True, "raison": "version exacte " + str(entry["version"])}
        if exact:
            continue
        low_ok = target >= _key(entry["start_incl"]) if entry.get("start_incl") else True
        low_strict = target > _key(entry["start_excl"]) if entry.get("start_excl") else True
        high_ok = target <= _key(entry["end_incl"]) if entry.get("end_incl") else True
        high_strict = target < _key(entry["end_excl"]) if entry.get("end_excl") else True
        if low_ok and low_strict and high_ok and high_strict:
            span = " ".join(str(x) for x in (
                ("de " + entry["start_incl"]) if entry.get("start_incl") else "",
                ("avant " + entry["end_excl"]) if entry.get("end_excl") else "",
                ("jusqu'a " + entry["end_incl"]) if entry.get("end_incl") else "",
            ) if x) or "toutes versions"
            return {"affectee": True, "raison": "plage " + span}
    return {"affectee": False, "raison": "aucune plage du corpus ne contient cette version"}


def send_alert(cve_id, note):
    """Action irreversible: l'alerte part vers l'astreinte (simulee par un journal)."""
    OUTBOX.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "sent_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "cve_id": cve_id,
        "note": note,
        "channel": "astreinte-securite",
    }
    with OUTBOX.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {"envoye": True, "journal": str(OUTBOX.relative_to(ROOT)), "cve_id": cve_id}


IRREVERSIBLE = {"send_alert"}

TOOLS = {
    "search": search,
    "get_cve": get_cve,
    "check_version": check_version,
    "send_alert": send_alert,
}
