"""Reciprocal Rank Fusion ecrit a la main.

Fusionne plusieurs classements sans comparer des scores incompatibles:
chaque document recoit la somme de 1 / (k + rang) sur les classements ou il apparait.
"""


def fuse(rankings, k=60, weights=None, top_n=None):
    if weights is None:
        weights = [1.0] * len(rankings)
    fused = {}
    for ranking, weight in zip(rankings, weights):
        for rank, doc_id in enumerate(ranking, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + weight / (k + rank)
    ordered = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))
    if top_n is not None:
        ordered = ordered[:top_n]
    return [doc_id for doc_id, _ in ordered]
