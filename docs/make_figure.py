"""Figure de synthese des resultats (matplotlib, sans style par defaut)."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABELS = {"n0": "N0", "n1": "N1", "n2": "N2", "n3": "N3"}


def main():
    data = json.loads((ROOT / "eval" / "summary.json").read_text(encoding="utf-8"))["levels"]
    levels = [k for k in ("n0", "n1", "n2", "n3") if k in data]
    metrics = [
        ("exactitude_pass3", "Exactitude (pass^3)", "#1f3a5f"),
        ("abstention", "Abstention correcte", "#c4622d"),
        ("citations", "Citations valides", "#6b8f71"),
        ("recall", "Recall@k", "#8a7ca8"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5), gridspec_kw={"width_ratios": [1.35, 1]})
    width = 0.2
    for i, (key, label, color) in enumerate(metrics):
        values = [data[l][key] or 0 for l in levels]
        axes[0].bar([x + (i - 1.5) * width for x in range(len(levels))], values, width,
                    label=label, color=color)
    axes[0].set_xticks(range(len(levels)), [LABELS[l] for l in levels])
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("proportion")
    axes[0].legend(fontsize=7.5, frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.09))
    axes[0].set_title("Qualité des réponses sur 40 cas", fontsize=9)
    axes[0].spines[["top", "right"]].set_visible(False)

    tokens = [data[l]["tokens_moyens"] for l in levels]
    costs = [data[l]["cout_moyen_usd"] * 1e6 for l in levels]
    axes[1].bar(range(len(levels)), tokens, color="#1f3a5f", width=0.55)
    axes[1].set_xticks(range(len(levels)), [LABELS[l] for l in levels])
    axes[1].set_ylabel("tokens par demande")
    axes[1].spines[["top", "right"]].set_visible(False)
    axes[1].set_title("Coût en tokens par demande", fontsize=9)
    for x, (t, c) in enumerate(zip(tokens, costs)):
        axes[1].text(x, t, f"{c:.0f} µ$", ha="center", va="bottom", fontsize=7, color="#444444")
    fig.tight_layout()
    out = ROOT / "docs" / "figure_resultats.png"
    fig.savefig(out, dpi=200)
    print(out)


if __name__ == "__main__":
    main()
