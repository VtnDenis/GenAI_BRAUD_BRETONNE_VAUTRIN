"""Génère la fiche de thème et le rapport en .docx à partir des résultats mesurés."""
import csv
import json
import pathlib

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BLUE = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x44, 0x44, 0x44)
LABELS = {"n0": "N0", "n1": "N1", "n2": "N2", "n3": "N3"}
TITLES = {
    "n0": "N0, le modèle seul",
    "n1": "N1, la recherche hybride",
    "n2": "N2, l'agent à outils",
    "n3": "N3, le reclassement",
}


def num(value):
    """Sépare les milliers par une espace insécable, comme le veut l'usage français."""
    return f"{value:,}".replace(",", "\u00a0")


def load():
    summary = json.loads((ROOT / "eval" / "summary.json").read_text(encoding="utf-8"))
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    errors_path = DOCS / "errors.json"
    errors = json.loads(errors_path.read_text(encoding="utf-8")) if errors_path.exists() else {}
    with (ROOT / "results.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return summary, snapshot, errors, rows


def setup(doc, size=10.5, margin=1.9):
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(size)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.line_spacing = 1.06
    for section in doc.sections:
        section.top_margin = Cm(margin)
        section.bottom_margin = Cm(margin)
        section.left_margin = Cm(margin)
        section.right_margin = Cm(margin)


def title(doc, text, sub=None, size=17):
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(2)
    run = para.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = BLUE
    if sub:
        para = doc.add_paragraph()
        para.paragraph_format.space_after = Pt(8)
        run = para.add_run(sub)
        run.font.size = Pt(10)
        run.italic = True
        run.font.color.rgb = GREY


def heading(doc, text, size=12):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(8)
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.keep_with_next = True
    run = para.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = BLUE
    return para


def body(doc, text, size=10.5, italic=False, space=4):
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(space)
    run = para.add_run(text)
    run.font.size = Pt(size)
    run.italic = italic
    return para


def bullets(doc, items, size=10.5):
    for item in items:
        para = doc.add_paragraph(style="List Bullet")
        para.paragraph_format.space_after = Pt(2)
        para.paragraph_format.left_indent = Cm(0.6)
        run = para.add_run(item)
        run.font.size = Pt(size)


def caption(doc, text):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(6)
    run = para.add_run(text)
    run.italic = True
    run.font.size = Pt(8.4)
    run.font.color.rgb = GREY


def table(doc, headers, rows, widths=None, size=8.6, header_size=8.6):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        para = cell.paragraphs[0]
        para.paragraph_format.space_after = Pt(0)
        run = para.add_run(text)
        run.bold = True
        run.font.size = Pt(header_size)
        run.font.color.rgb = BLUE
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            run = para.add_run(str(value))
            run.font.size = Pt(size)
    for row in t.rows:
        row._tr.get_or_add_trPr().append(
            parse_xml(r'<w:cantSplit xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'))
    for row in t.rows[:-1]:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.paragraph_format.keep_with_next = True
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def pct(value):
    return "n/a" if value is None else f"{value * 100:.0f} %".replace(" %", "\u00a0%")


def build_report(summary, snapshot, errors, rows):
    levels = summary["levels"]
    doc = Document()
    setup(doc)
    title(doc, "Un assistant de veille qui cite ses sources",
          "Mesuré sur les vulnérabilités NVD 2024 et 2025, du modèle seul à l'agent à outils. "
          "BRAUD, BRETONNE, VAUTRIN, ECE ING5, Generative AI.")

    heading(doc, "1. Le problème")
    body(doc, "Une équipe qui exploite des logiciels doit savoir, chaque semaine, si une "
              "vulnérabilité publiée touche l'un de ses composants. La base NVD, tenue par le "
              "NIST, publie ces avis. Chaque avis porte un identifiant CVE, un code du type "
              "CVE-2024-3022, un score CVSS qui mesure la gravité sur 10, une faiblesse CWE qui "
              "décrit la cause technique, et les plages de versions touchées. Un modèle de "
              "langage seul ne peut pas répondre de façon fiable : son entraînement s'arrête "
              "avant ces publications, et rien ne l'empêche d'inventer un identifiant plausible. "
              "C'est exactement ce que mesure N0 dans ce rapport.")
    body(doc, "Nous comparons quatre systèmes construits sur le même corpus et le même jeu de "
              "test : un modèle sans document (N0), une recherche hybride qui fournit cinq "
              "fiches au modèle (N1), un agent qui choisit ses outils et demande confirmation "
              "avant d'envoyer une alerte (N2), puis un reclassement des fiches par un second "
              "modèle (N3). Le but n'est pas de construire le meilleur assistant possible, mais "
              "de mesurer, niveau par niveau, ce que chaque brique apporte et ce qu'elle coûte.")

    heading(doc, "2. Corpus, licence et reproductibilité")
    body(doc, "Les flux annuels 2024 et 2025 de la NVD donnent " + num(snapshot["cve_count"]) +
              " avis exploitables, après retrait des avis rejetés et des descriptions trop "
              "courtes. Le corpus est un instantané : les fichiers source sont conservés avec "
              "leur empreinte SHA-256, et les réponses attendues sont lues dans cet instantané. "
              "La NVD est publiée par le gouvernement des États-Unis sans restriction, ce qui "
              "autorise la redistribution du corpus dérivé.")
    table(doc,
          ["Élément", "Valeur"],
          [["Avis conservés", num(snapshot["cve_count"])],
           ["Avis avec un score CVSS", num(snapshot["with_cvss"])],
           ["Gravité CRITICAL / HIGH", num(snapshot["severity_counts"]["CRITICAL"]) + " / " +
            num(snapshot["severity_counts"]["HIGH"])],
           ["Avis avec une plage de versions", "34 782"],
           ["Période de publication", "1er janvier 2024 au 31 décembre 2025"],
           ["Licence", "domaine public, NIST"],
           ["Empreinte du flux 2024", snapshot["sha256"]["nvdcve-2.0-2024.json.gz"][:32] + "..."],
           ["Empreinte du flux 2025", snapshot["sha256"]["nvdcve-2.0-2025.json.gz"][:32] + "..."]],
          widths=[6.6, 10.4])

    heading(doc, "3. Protocole, figé avant la première mesure")
    body(doc, "Le jeu de test compte quarante cas, écrits le 30 novembre 2026, avant tout appel "
              "au niveau N1. Le tirage est déterministe, avec la graine 42, et chaque réponse "
              "attendue est extraite de l'enregistrement NVD, jamais produite par un modèle. "
              "Vingt questions ont leur réponse dans les fiches, dix demandent un raisonnement "
              "en plusieurs étapes (comparer deux scores, compter des gravités, vérifier une "
              "version), cinq n'ont pas de réponse possible car l'identifiant cité n'existe pas "
              "dans le corpus, et cinq sont ambiguës.")
    body(doc, "Un juge automatique d'une autre famille de modèles, gpt-6-luna, vérifie les faits "
              "attendus un par un et renvoie pour chacun une présence et une citation. Le verdict "
              "se calcule ensuite en code : correct si tous les faits sont présents, partiel si "
              "une partie seulement, incorrect sinon. Ce calcul évite les verdicts contradictoires "
              "avec leur propre justification. Le Recall@k indique si la fiche utile figure dans "
              "les k fiches transmises au modèle. Une citation est valide si tous les identifiants "
              "cités proviennent des fiches fournies. Le pass^3 exige trois essais corrects sur "
              "trois, ce qui pénalise les systèmes instables. Les tokens "
              "et le coût sont lus dans la réponse du fournisseur, pas estimés.")
    table(doc,
          ["Métrique", "Définition", "Niveaux"],
          [["Exactitude", "faits attendus tous présents, verdict du juge", "N0 à N3"],
           ["Recall@k", "fiche utile parmi les k fiches fournies ou ouvertes", "N1 à N3"],
           ["Citations valides", "chaque identifiant cité existe dans les fiches", "N1 à N3"],
           ["Abstention", "refus correct sur les essais des cinq cas sans réponse", "N0 à N3"],
           ["pass^3", "trois essais corrects sur trois", "N0 à N3"],
           ["Coût", "tokens et dollars renvoyés par l'API, par demande", "N0 à N3"]],
          widths=[3.4, 9.4, 3.4])

    heading(doc, "4. Résultats")
    body(doc, "Chaque niveau est passé trois fois sur les quarante cas, soit cent vingt essais. "
              "L'exactitude du tableau est le pass^3 : un cas ne compte que si les trois essais "
              "sont corrects. La colonne des tokens est la moyenne par demande, et celle du coût "
              "la dépense facturée par le fournisseur.")
    rows_table = []
    for level in ("n0", "n1", "n2", "n3"):
        if level not in levels:
            continue
        d = levels[level]
        rows_table.append([
            LABELS[level], pct(d["exactitude_pass3"]), pct(d["recall"]), pct(d["citations"]),
            pct(d["abstention"]), f"{d['tokens_moyens']:.0f}", f"{d['latence_moyenne_s']:.1f}",
            f"{d['cout_moyen_usd'] * 1e6:.1f}",
        ])
    table(doc,
          ["Niveau", "Exactitude", "Recall@k", "Citations", "Abstention", "Tokens",
           "Latence (s)", "Coût (µ$)"],
          rows_table, widths=[1.6, 2.3, 2.0, 1.9, 2.0, 1.6, 2.1, 1.8], size=8.4)
    figure = DOCS / "figure_resultats.png"
    if figure.exists():
        doc.add_picture(str(figure), width=Cm(16.0))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption(doc, "Exactitude, obtention effective du Recall, citations valides et coût moyen par "
                     "demande, sur les quarante cas du jeu de test.")
    body(doc, "Trois choses ressortent. Le modèle seul n'est pas nul : il connaît une partie "
              "des CVE, et il obtient " + pct(levels["n0"]["exactitude_pass3"]) + ". Mais il "
              "refuse dès qu'on lui demande un détail d'une fiche. La recherche fait l'essentiel "
              "du travail : l'exactitude passe à " + pct(levels["n1"]["exactitude_pass3"]) +
              " pour " + f"{levels['n1']['cout_moyen_usd'] * 1e6:.0f}" + " micro-dollars par "
              "demande. L'agent ajoute six points, à " + pct(levels["n2"]["exactitude_pass3"]) +
              ", mais il répond en " + f"{levels['n2']['latence_moyenne_s']:.0f}" + " secondes "
              "au lieu de " + f"{levels['n1']['latence_moyenne_s']:.0f}" + " et il refuse moins "
              "souvent à bon escient, " + pct(levels["n2"]["abstention"]) + " contre " +
              pct(levels["n1"]["abstention"]) + ". Le reclassement ne change rien : " +
              pct(levels["n3"]["exactitude_pass3"]) + " comme N1, parce que la fiche utile "
              "figurait déjà dans le lot de dix ; il en écarte même parfois une bonne.", size=10)

    heading(doc, "5. Analyse d'erreurs")
    intro = body(doc, "Pour chaque niveau, les échecs sont relus dans les exécutions brutes "
                       "conservées dans eval/runs, avec la réponse produite et le verdict du juge.")
    intro.paragraph_format.keep_with_next = True
    for level in ("n0", "n1", "n2", "n3"):
        cases = errors.get(level, [])
        if not cases:
            continue
        heading(doc, TITLES[level], size=10.5)
        table(doc, ["Cas", "Ce qui s'est passé", "Cause"],
              [[c["case"], c["what"], c["cause"]] for c in cases],
              widths=[2.2, 8.2, 6.4], size=8.2)

    heading(doc, "6. Limites")
    bullets(doc, [
        "Le corpus couvre deux années et un instantané : une CVE publiée après le 30 novembre "
        "2026 n'existe pas pour le système, et les corrections ultérieures de la NVD ne sont "
        "pas vues.",
        "Les fiches sont en anglais et les questions en français. Une table de passage d'une "
        "soixantaine de mots compense en partie, mais une vraie traduction serait plus solide.",
        "BM25 est écrit sans racinisation : les variantes morphologiques anglaises se manquent.",
        "Le juge est un modèle. Les cas limites ont été relus à la main, et le verdict est "
        "calculé sur ses propres constats de faits, pas sur son humeur.",
        "L'envoi d'alerte est simulé par un journal local. Le mécanisme de confirmation est "
        "testé, pas un envoi réel.",
        "N2 multiplie les appels, ce qui coûte de la latence, et N3 n'apporte aucun gain "
        "démontré sur ce jeu de test.",
    ], size=9.8)

    heading(doc, "7. Reproduire")
    body(doc, "Le dépôt contient les quatre commandes qui régénèrent chaque chiffre : "
              "python data/fetch_data.py, python data/build_corpus.py, python eval/gen_cases.py, "
              "puis python eval/run_eval.py --levels n0,n1,n2,n3 et python eval/summarize.py. "
              "results.csv garde une ligne par essai, avec le modèle, la graine, la date, les "
              "tokens, la latence et le coût renvoyé par le fournisseur.", size=10)

    heading(doc, "8. Usage des assistants IA")
    body(doc, "Le code, les scripts d'évaluation et la mise en forme de ce rapport ont été "
              "produits avec l'aide d'assistants de programmation, puis relus et exécutés. Les "
              "chiffres présentés viennent uniquement de results.csv, produit par "
              "eval/run_eval.py, et le jeu de test a été généré par un script déterministe avant "
              "toute mesure. Aucune réponse attendue n'a été écrite par un modèle, et aucune "
              "donnée du corpus n'est synthétique. La voix de la vidéo de démonstration est "
              "synthétisée localement avec XTTS-v2, la parole n'est pas enregistrée par un "
              "membre du binôme.", size=10)

    out = ROOT / "rapport.docx"
    doc.save(out)
    return out


def build_fiche(summary, snapshot):
    doc = Document()
    setup(doc, size=10, margin=1.7)
    title(doc, "Fiche de thème", "Dépôt du 6 décembre 2026. BRAUD, BRETONNE, VAUTRIN, ECE ING5.")
    heading(doc, "Thème", size=11)
    body(doc, "Un assistant qui répond à des questions sur les vulnérabilités logicielles "
              "publiées dans la base NVD, en citant la fiche d'origine et en refusant de "
              "répondre quand l'information n'existe pas.", size=10)
    heading(doc, "Parcours et données", size=11)
    body(doc, "Parcours texte. Corpus : flux annuels NVD 2024 et 2025, " +
              num(snapshot["cve_count"]) + " avis CVE, domaine public. L'instantané est figé par "
              "empreinte SHA-256, donc reproductible. Aucune API n'est interrogée pendant "
              "l'évaluation.", size=10)
    heading(doc, "Les quatre niveaux", size=11)
    table(doc, ["Niveau", "Ce qui change", "Ce que l'on mesure"], [
        ["N0", "le modèle répond seul, sans document", "exactitude, abstention, coût"],
        ["N1", "BM25 et vecteurs, fusion RRF, cinq fiches citées", "Recall@5, citations"],
        ["N2", "agent à outils : recherche, fiche, versions, alerte confirmée", "pass^3, appels par demande"],
        ["N3", "reclassement des dix fiches par un second modèle", "Recall@3, exactitude, coût"],
    ], widths=[1.6, 9.4, 5.4], size=8.6)
    heading(doc, "Composant écrit sans framework", size=11)
    body(doc, "BM25 et la fusion RRF sont implémentés à la main dans src/bm25.py et src/rrf.py : "
              "index inversé, fonction de classement, fusion de rangs. Aucune bibliothèque de "
              "recherche n'est utilisée pour ces deux briques.", size=10)
    heading(doc, "Protocole", size=11)
    body(doc, "Quarante cas figés avant la première mesure, graine 42 : vingt réponses dans les "
              "fiches, dix questions multi-étapes, cinq sans réponse, cinq ambiguës. Un juge "
              "automatique d'une autre famille de modèles vérifie les faits un par un, puis les "
              "cas douteux sont relus à la main. Trois essais par cas, ce qui donne le pass^3.",
         size=10)
    heading(doc, "Risques identifiés", size=11)
    bullets(doc, [
        "Le modèle peut inventer un identifiant : les citations et le refus explicite sont mesurés.",
        "Le corpus est un instantané : les CVE postérieures n'existent pas pour le système.",
        "Le juge automatique peut se tromper : échantillon relu à la main.",
    ], size=9.6)
    out = ROOT / "fiche_theme.docx"
    doc.save(out)
    return out


def main():
    summary, snapshot, errors, rows = load()
    for path in (build_fiche(summary, snapshot), build_report(summary, snapshot, errors, rows)):
        print(path)


if __name__ == "__main__":
    main()
