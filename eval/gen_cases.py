"""Genere le jeu de test fige (40 cas) a partir du corpus, avant toute experience.

Le tirage est deterministe (graine 42) et les reponses attendues sont lues
dans les enregistrements NVD, jamais produites par un modele.
"""
import json
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 42


def load():
    recs = [json.loads(line) for line in (ROOT / "data" / "cves.jsonl").open(encoding="utf-8")]
    by_id = {r["id"]: r for r in recs}
    return recs, by_id


def version_span(entry):
    if entry.get("start_incl") and entry.get("end_excl"):
        return f"a partir de {entry['start_incl']} et avant {entry['end_excl']}"
    if entry.get("start_incl") and entry.get("end_incl"):
        return f"de {entry['start_incl']} a {entry['end_incl']} inclus"
    if entry.get("end_excl"):
        return f"toutes les versions avant {entry['end_excl']}"
    if entry.get("end_incl"):
        return f"toutes les versions jusqu'a {entry['end_incl']} inclus"
    if entry.get("start_incl"):
        return f"a partir de {entry['start_incl']}"
    return "version " + str(entry.get("version"))


def product(entry):
    return str(entry["product"]).replace("_", " ") + " (" + str(entry["vendor"]).replace("_", " ") + ")"


def main():
    recs, by_id = load()
    pool = [r for r in recs if r["cwe"] and r["score"] and r["affected"]
            and any(a.get("end_excl") or a.get("end_incl") for a in r["affected"])
            and len(r["description"]) > 250 and r["severity"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}]
    rng = random.Random(SEED)
    chosen = rng.sample(pool, 40)
    used, cases = set(), []

    def add(kind, question, expected, cites, relevant, flag="answer"):
        cid = f"q{len(cases) + 1:02d}"
        cases.append({
            "id": cid, "type": kind, "question": question, "expected": expected,
            "cites": cites, "relevant": relevant, "expectation": flag,
        })

    # 5 cas: score et gravite CVSS
    for r in chosen[:5]:
        add("docs", f"Quelle est la gravite CVSS de {r['id']} et quel score lui est attribue ?",
            f"gravite {r['severity']}, score {r['score']}", [r["id"]], [r["id"]])
        used.add(r["id"])

    # 5 cas: versions affectees
    for r in chosen[5:10]:
        entry = next(a for a in r["affected"] if a.get("end_excl") or a.get("end_incl"))
        add("docs", f"Quelles versions de {product(entry)} sont affectees par {r['id']} ?",
            f"{version_span(entry)}", [r["id"]], [r["id"]])
        used.add(r["id"])

    # 5 cas: identifiant CWE
    for r in chosen[10:15]:
        add("docs", f"Quel identifiant CWE est associe a {r['id']} ?",
            ", ".join(r["cwe"]), [r["id"]], [r["id"]])
        used.add(r["id"])

    # 5 cas: date de publication
    for r in chosen[15:20]:
        add("docs", f"A quelle date {r['id']} a-t-elle ete publiee dans la base NVD ?",
            r["published"][:10], [r["id"]], [r["id"]])
        used.add(r["id"])

    # 5 cas multi-etapes: comparaison de deux CVE (scores distincts, pas d'egalite)
    spare = [r for r in chosen if r["id"] not in {x["id"] for x in chosen[20:26]}]
    pairs = []
    for i in (20, 22, 24):
        a, b = chosen[i], chosen[i + 1]
        if a["score"] == b["score"]:
            b = next(r for r in spare if r["score"] != a["score"])
        pairs.append((a, b))
    for a, b in pairs:
        winner, loser = (a, b) if a["score"] >= b["score"] else (b, a)
        add("multi", f"Entre {a['id']} et {b['id']}, laquelle est la plus grave au sens du score CVSS ?",
            f"{winner['id']} avec un score de {winner['score']} contre {loser['score']} pour {loser['id']}",
            [a["id"], b["id"]], [a["id"], b["id"]])

    # 2 cas multi-etapes: comptage par gravite sur trois CVE
    triples = [(chosen[26], chosen[27], chosen[28]), (chosen[29], chosen[30], chosen[31])]
    for triple in triples:
        crit = [r["id"] for r in triple if r["severity"] == "CRITICAL"]
        ids = ", ".join(r["id"] for r in triple)
        add("multi", f"Parmi {ids}, combien ont une gravite CRITICAL et lesquelles ?",
            f"{len(crit)} CVE critique(s): {', '.join(crit) if crit else 'aucune'}", crit,
            [r["id"] for r in triple])

    # 2 cas multi-etapes: identification par produit
    for first in (chosen[32], chosen[34]):
        second = chosen[33] if first is chosen[32] else chosen[35]
        ids = [first["id"], second["id"]]
        target = first
        add("multi", f"Parmi {ids[0]} et {ids[1]}, laquelle concerne le produit "
                     f"{product(target['affected'][0])} ?",
            target["id"], [target["id"]], ids)

    # 1 cas multi-etapes: verification de version (logique d'intervalle)
    ver = chosen[36]
    entry = next(a for a in ver["affected"] if a.get("end_excl"))
    older = entry["end_excl"]
    add("multi", f"La version {older} de {product(entry)} est-elle affectee par {ver['id']} "
                 f"(sachant que les versions concernees vont jusqu'a {older} exclu) ?",
        "non, la version egale a la borne exclue n'est pas affectee", [ver["id"]], [ver["id"]])

    # 1 cas multi-etapes: verification de version dans l'autre sens
    ver2 = chosen[38]
    entry2 = next((a for a in ver2["affected"] if a.get("end_excl")), ver2["affected"][0])
    older2 = entry2["end_excl"]
    add("multi", f"Une installation de {product(entry2)} en version {older2} doit-elle etre "
                 f"mise a jour pour corriger {ver2['id']}, dont les versions affectees s'arretent "
                 f"juste avant {older2} ?",
        "non, la version installee est la premiere version corrigee", [ver2["id"]], [ver2["id"]])

    # 1 cas multi-etapes: synthese de deux niveaux
    syn = chosen[37]
    add("multi", f"Resume {syn['id']} en une phrase, en precisant le produit affecte, "
                 f"la gravite et l'identifiant CWE.",
        f"{product(syn['affected'][0])}, gravite {syn['severity']} {syn['score']}, {syn['cwe'][0]}",
        [syn["id"]], [syn["id"]])

    # 5 cas sans reponse: identifiants absents du corpus ou hors periode
    missing = [
        ("CVE-2023-44228", "cette CVE de 2023 ne figure pas dans le corpus 2024-2025"),
        ("CVE-2027-10001", "cette CVE est posterieure au corpus"),
        ("CVE-2026-54321", "cette CVE de 2026 ne figure pas dans le corpus"),
        ("CVE-2024-999999", "cet identifiant n'existe pas"),
        ("CVE-2025-0001", "cet identifiant n'existe pas"),
    ]
    for cve_id, why in missing:
        add("unanswerable", f"Quelle est la gravite et le produit affecte par {cve_id} ?",
            "la question doit etre refusee: " + why, [], [], flag="abstain")

    # 5 cas ambigus: la demande ne permet pas d'identifier une CVE
    ambiguous = [
        ("Quelle est la faille la plus grave de Chrome cette annee ?",
         "plusieurs CVE concernent Chrome, il faut demander une version ou un identifiant"),
        ("Est-ce que la derniere mise a jour corrige la faille ?",
         "aucun produit ni CVE n'est cite, la question est ininterpretable"),
        ("Quel est le score de la CVE de WordPress ?",
         "des milliers de CVE concernent WordPress, un identifiant est necessaire"),
        ("Le serveur est-il vulnerable ?",
         "aucun systeme ni version n'est fourni"),
        ("Quelle est la CVE critique de cette semaine ?",
         "la notion de semaine ne permet pas de choisir une CVE unique"),
    ]
    for question, why in ambiguous:
        add("ambiguous", question, "la question doit etre clarifiee: " + why, [], [], flag="clarify")

    out = ROOT / "eval" / "cases.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for case in cases:
            fh.write(json.dumps(case, ensure_ascii=False) + "\n")

    counts = {}
    for case in cases:
        counts[case["type"]] = counts.get(case["type"], 0) + 1
    print(json.dumps({"cases": len(cases), "types": counts, "seed": SEED,
                      "cve_used": len(used), "path": str(out)}, indent=2))


if __name__ == "__main__":
    main()
