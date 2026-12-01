"""BM25 ecrit a la main: index inverse, fonction de classement, recherche.

C'est le composant demande par l'enonce: aucune bibliotheque de recherche
n'est utilisee, l'algorithme est visible et modifiable.
"""
import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9._-]*")
STOPWORDS = set(
    """a an and are as at be been being but by can could did do does for from had has have
    how i if in into is it its may might more most no not of on or other our over shall should
    so some such than that the their them then there these they this those to under up was we
    were what when where which while who whom why will with would you your""".split()
)


def tokenize(text):
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


class BM25:
    def __init__(self, documents, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.lengths = []
        self.postings = {}
        doc_freq = Counter()
        for doc_id, text in enumerate(documents):
            counts = Counter(tokenize(text))
            self.lengths.append(sum(counts.values()))
            for term, freq in counts.items():
                self.postings.setdefault(term, []).append((doc_id, freq))
                doc_freq[term] += 1
        self.size = len(documents)
        self.avg_len = sum(self.lengths) / max(1, self.size)
        # Variante de Robertson: toujours positive, stable sur petits corpus.
        self.idf = {
            term: math.log(1 + (self.size - freq + 0.5) / (freq + 0.5))
            for term, freq in doc_freq.items()
        }

    def scores(self, query):
        result = {}
        for term in tokenize(query):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc_id, freq in self.postings[term]:
                norm = 1 - self.b + self.b * self.lengths[doc_id] / self.avg_len
                result[doc_id] = result.get(doc_id, 0.0) + idf * freq * (self.k1 + 1) / (
                    freq + self.k1 * norm
                )
        return result

    def search(self, query, k=50):
        scored = self.scores(query)
        ranking = sorted(scored.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        return [doc_id for doc_id, _ in ranking]
