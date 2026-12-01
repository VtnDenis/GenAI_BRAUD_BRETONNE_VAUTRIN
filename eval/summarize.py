"""Calcule les indicateurs du rapport a partir de results.csv."""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results.csv"
LEVELS = ["n0", "n1", "n2", "n3"]


def load():
    with RESULTS.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        for key in ("correct", "abstained", "cites_ok", "recall_k"):
            row[key] = int(row[key] or 0)
        row["recall"] = int(row["recall"]) if row["recall"] else None
        for key in ("tokens_in", "tokens_out"):
            row[key] = int(row[key] or 0)
        for key in ("latency_s", "cost_usd"):
            row[key] = float(row[key] or 0)
    return rows


def summarize(rows):
    out = {}
    for level in LEVELS:
        subset = [r for r in rows if r["level"] == level]
        if not subset:
            continue
        cases = {}
        for row in subset:
            cases.setdefault(row["case_id"], []).append(row)
        answered = [r for r in subset if r["expectation"] == "answer"]
        retrieved = [r for r in subset if r["recall"] is not None]
        abstain = [r for r in subset if r["expectation"] == "abstain"]
        out[level] = {
            "essais": len(subset),
            "exactitude_essais": round(sum(r["correct"] for r in subset) / len(subset), 3),
            "exactitude_pass3": round(sum(all(x["correct"] for x in v) for v in cases.values()) / len(cases), 3),
            "abstention": round(sum(r["correct"] for r in abstain) / len(abstain), 3) if abstain else None,
            "citations": round(sum(r["cites_ok"] for r in answered) / len(answered), 3) if answered else None,
            "recall": round(sum(r["recall"] for r in retrieved) / len(retrieved), 3) if retrieved else None,
            "tokens_moyens": round(sum(r["tokens_in"] + r["tokens_out"] for r in subset) / len(subset), 1),
            "latence_moyenne_s": round(sum(r["latency_s"] for r in subset) / len(subset), 2),
            "cout_moyen_usd": round(sum(r["cost_usd"] for r in subset) / len(subset), 6),
            "cout_total_usd": round(sum(r["cost_usd"] for r in subset), 4),
            "erreurs": sum(1 for r in subset if not r["correct"]),
        }
    return out


def by_type(rows):
    out = {}
    for level in LEVELS:
        for kind in ("docs", "multi", "unanswerable", "ambiguous"):
            subset = [r for r in rows if r["level"] == level and r["type"] == kind]
            if subset:
                out.setdefault(level, {})[kind] = round(sum(r["correct"] for r in subset) / len(subset), 3)
    return out


def main():
    rows = load()
    data = {"levels": summarize(rows), "by_type": by_type(rows), "rows": len(rows)}
    (ROOT / "eval" / "summary.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps(data["levels"], indent=2))


if __name__ == "__main__":
    main()
