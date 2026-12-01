# Veille CVE, un assistant qui cite ses sources

Quatre systèmes qui répondent à des questions sur les vulnérabilités logicielles publiées dans la NVD en 2024 et 2025, mesurés sur le même jeu de test de 40 cas.

| Niveau | Ce qu'il ajoute |
|---|---|
| N0 | le modèle répond seul, sans document |
| N1 | recherche hybride (BM25 + vecteurs + fusion RRF), cinq fiches citées |
| N2 | agent qui choisit ses outils et demande confirmation avant un envoi irréversible |
| N3 | reclassement des dix meilleures fiches par un second modèle |

## Résultats mesurés

<!-- RESULTS -->

| Niveau | Exactitude (pass^3) | Recall@k | Citations | Abstention | Latence | Coût par demande |
|---|---|---|---|---|---|---|
| N0 | 18 % | 0 % | 0 % | 100 % | 5,4 s | 274,0 µ$ |
| N1 | 88 % | 100 % | 99 % | 80 % | 7,4 s | 256,0 µ$ |
| N2 | 95 % | 100 % | 100 % | 73 % | 26,5 s | 378,0 µ$ |
| N3 | 88 % | 100 % | 99 % | 80 % | 5,8 s | 428,0 µ$ |

N0 ne consulte aucune fiche : son Recall@k et ses citations valent zéro par construction. L'abstention ne porte que sur les cinq cas sans réponse.

## Installer

Python 3.12 (Chainlit ne supporte pas 3.14) :

```bash
uv venv -p 3.12 .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

Copiez `.env.example` en `.env` et renseignez la clé API et l'URL de base.

## Données

```bash
python data/fetch_data.py      # télécharge les flux NVD 2024 et 2025, vérifie les empreintes
python data/build_corpus.py    # écrit data/cves.jsonl et data/snapshot.json
python src/index.py            # calcule les embeddings et l'index BM25
```

Le corpus n'est pas versionné, il se reconstruit depuis la NVD, dont les empreintes SHA-256 sont figées dans `data/snapshot.json`.

## Évaluer

```bash
python eval/gen_cases.py                                   # 40 cas, graine 42
python eval/run_eval.py --levels n0,n1,n2,n3 --workers 6    # écrit results.csv
python eval/summarize.py                                   # écrit eval/summary.json
```

`results.csv` contient une ligne par essai, avec le modèle, la graine, la date, les tokens, la latence et le coût renvoyé par le fournisseur.

## Interface

```bash
chainlit run app.py
```

Ouvrez http://localhost:8000, choisissez un niveau dans les boutons, posez une question.

## Documents

```bash
python docs/make_figure.py
python docs/build_docs.py
powershell -File docs/to_pdf.ps1 -Docx "$PWD\rapport.docx" -Pdf "$PWD\rapport.pdf"
```

## Vidéo

`video.mp4` (4 minutes 42) est fournie dans le dépôt : tournage de l'interface par
`docs/record_video.py` (frappe visible, légendes incrustées, chaque scène tenue le temps
de sa phrase), voix off synthétisée localement avec XTTS-v2 par `docs/voiceover.py`
(phrase par phrase, vitesse et hauteur variables, respiration entre les phrases),
recadrage en zoom lent de chaque scène par `docs/assemble_video.py`, puis `docs/mux_video.py`
place chaque phrase sur l'instant réel de sa scène.

```bash
python docs/voiceover.py        # écrit docs/voice/*.wav et voice_timing.json
python docs/record_video.py     # filmage, écrit docs/video_marks.json
python docs/assemble_video.py   # recadre chaque scène, recolle, écrit video.mp4
python docs/mux_video.py        # ajoute la voix et normalise le son
```

La synthèse demande `pip install coqui-tts torch torchaudio` et un GPU ; elle n'est
pas nécessaire pour refaire les mesures.

## Structure

```
src/          n0.py n1.py n2.py n3.py rag.py bm25.py rrf.py tools.py prompts.py llm.py
eval/         gen_cases.py cases.jsonl judge.py run_eval.py summarize.py
data/         fetch_data.py build_corpus.py
docs/         build_docs.py make_figure.py record_video.py voiceover.py mux_video.py slides/
app.py        interface Chainlit
results.csv   une ligne par essai
```

## Licence et usage

Le corpus dérivé de la NVD, publiée par le NIST, est dans le domaine public. Le code de ce dépôt est fourni tel quel pour un usage pédagogique.

## Usage des assistants IA

Le code et les documents ont été produits avec l'aide d'assistants de programmation, puis relus et exécutés. Les chiffres viennent de `results.csv`, le jeu de test d'un script déterministe antérieur aux mesures.
