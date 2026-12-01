"""Corpus CVE et recherche hybride (BM25 + vecteurs, fusion RRF)."""
import json
import pathlib
import pickle
import re

import numpy as np

import bm25

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = DATA / "cache"

CVE_RE = re.compile(r"CVE-\d{4}-\d{4,7}", re.IGNORECASE)

# Les questions sont en francais, le corpus en anglais: petite table de passage.
# Sans elle, BM25 classe sur des mots vides francais qui n'existent pas dans les fiches.
FR_EN = {
    "gravite": "severity", "severite": "severity", "criticite": "severity",
    "faiblesse": "weakness", "faiblesses": "weakness cwe", "type": "cwe",
    "produit": "product", "produits": "product", "editeur": "vendor",
    "affecte": "affected", "affectee": "affected", "affectees": "affected",
    "affectes": "affected", "touche": "affected", "touchee": "affected",
    "publiee": "published", "publie": "published", "date": "published",
    "critique": "critical", "critiques": "critical", "grave": "severity",
    "faille": "vulnerability", "vulnerabilite": "vulnerability",
    "corrige": "fixed", "corrigee": "fixed", "correction": "fixed",
    "version": "version", "versions": "version", "impact": "impact",
    "resume": "summary", "resumer": "summary", "description": "description",
    "concerne": "affects", "concernent": "affects", "combien": "how many",
    "quelle": "", "quel": "", "quelles": "", "quels": "", "est": "", "sont": "",
    "dans": "", "pour": "", "avec": "", "sur": "", "des": "", "les": "", "une": "",
    "un": "", "du": "", "au": "", "aux": "", "par": "", "que": "", "qui": "",
    "et": "", "ou": "", "ne": "", "pas": "", "sachant": "", "doit": "", "etre": "",
    "mise": "update", "jour": "update", "entre": "", "plus": "most",
    "annee": "year", "semaine": "week", "installation": "install",
    "premiere": "first", "derniere": "latest",
}


def expand(query):
    """Traduit les mots de question francais et conserve les identifiants."""
    words = []
    for word in re.split(r"\s+", query):
        key = word.lower().strip("?,.:;!()'")
        words.append(FR_EN.get(key, word))
    return " ".join(w for w in words if w)


class Corpus:
    def __init__(self):
        self.records = [json.loads(line) for line in (DATA / "cves.jsonl").open(encoding="utf-8")]
        self.index_of = {r["id"]: i for i, r in enumerate(self.records)}
        self.texts = [r["text"] for r in self.records]
        self._bm25 = None
        self._vectors = None

    def __len__(self):
        return len(self.records)

    @property
    def bm25(self):
        if self._bm25 is None:
            path = CACHE / "bm25.pkl"
            if path.exists():
                self._bm25 = pickle.loads(path.read_bytes())
            else:
                CACHE.mkdir(parents=True, exist_ok=True)
                self._bm25 = bm25.BM25(self.texts)
                path.write_bytes(pickle.dumps(self._bm25, protocol=5))
        return self._bm25

    @property
    def vectors(self):
        if self._vectors is None:
            self._vectors = np.load(CACHE / "embeddings.npy")
        return self._vectors

    def get(self, cve_id):
        index = self.index_of.get(cve_id.upper().strip())
        return self.records[index] if index is not None else None

    def exact_ids(self, query):
        """Identifiants cites dans la question et presents dans le corpus."""
        found = []
        for raw in CVE_RE.findall(query):
            index = self.index_of.get(raw.upper())
            if index is not None and index not in found:
                found.append(index)
        return found

    def search_bm25(self, query, k=50):
        return self.bm25.search(expand(query), k)

    def search_dense(self, query, k=50):
        import llm

        vector, _ = llm.embed([expand(query)])
        return self.search_vector(np.array(vector[0], dtype=np.float32), k)

    def search_vector(self, vector, k=50):
        scores = self.vectors @ vector
        order = np.argpartition(-scores, k)[:k]
        return [int(i) for i in order[np.argsort(-scores[order])]]

    def search(self, query, k=5, pool=50, mode="hybrid"):
        exact = self.exact_ids(query)
        if mode == "bm25":
            ranked = self.search_bm25(query, k + len(exact))
        elif mode == "dense":
            ranked = self.search_dense(query, k + len(exact))
        else:
            ranked = rrf.fuse(
                [self.search_bm25(query, pool), self.search_dense(query, pool)],
                top_n=k + len(exact),
            )
        # Un identifiant present dans le corpus est un signal exact: il passe devant.
        ids = exact + [i for i in ranked if i not in exact]
        return [self.records[i] for i in ids[:k]]


import rrf  # noqa: E402  (place apres la classe pour rester lisible)
