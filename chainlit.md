# Assistant de veille CVE

Ce chat répond à des questions sur les vulnérabilités publiées en 2024 et 2025 dans la base NVD.

**Les quatre niveaux**

- **N0**, le modèle répond seul, avec ses connaissances. Il ne voit aucune fiche.
- **N1**, une recherche hybride (BM25 écrit à la main, vecteurs, fusion RRF) sélectionne cinq fiches, puis le modèle répond en les citant.
- **N2**, un agent choisit lui-même ses outils : recherche, lecture de fiche, vérification de version, envoi d'alerte. L'envoi d'alerte demande votre autorisation.
- **N3**, les dix meilleures fiches sont reclassées par un second modèle avant la réponse.

Posez une question en français, par exemple : *Quelles versions de ClearPass Policy Manager sont affectées par CVE-2024-26297 ?*
