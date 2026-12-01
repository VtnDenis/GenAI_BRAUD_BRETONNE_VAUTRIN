"""Inscrit le tableau de resultats dans le README, a partir de eval/summary.json."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABELS = {"n0": "N0", "n1": "N1", "n2": "N2", "n3": "N3"}
MARK = "<!-- RESULTS -->"


def pct(value):
    return "n/a" if value is None else f"{value * 100:.0f} %".replace(" ", "\u00a0")


def main():
    levels = json.loads((ROOT / "eval" / "summary.json").read_text(encoding="utf-8"))["levels"]
    lines = ["| Niveau | Exactitude (pass^3) | Recall@k | Citations | Abstention | Latence | Coût par demande |",
             "|---|---|---|---|---|---|---|"]
    for level, data in levels.items():
        latence = f"{data['latence_moyenne_s']:.1f}".replace(".", ",")
        cout = f"{data['cout_moyen_usd'] * 1e6:.1f}".replace(".", ",")
        lines.append("| {} | {} | {} | {} | {} | {} s | {} µ$ |".format(
            LABELS[level], pct(data["exactitude_pass3"]), pct(data["recall"]),
            pct(data["citations"]), pct(data["abstention"]), latence, cout))
    lines += ["", "N0 ne consulte aucune fiche : son Recall@k et ses citations valent zéro par "
                   "construction. L'abstention ne porte que sur les cinq cas sans réponse."]
    table = "\n".join(lines)
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    head, _, tail = text.partition(MARK)
    _, _, rest = tail.partition("\n## ")
    readme.write_text(head + MARK + "\n\n" + table + "\n\n## " + rest, encoding="utf-8")
    print(table)


if __name__ == "__main__":
    main()
