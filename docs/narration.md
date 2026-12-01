# Narration de la vidéo (à enregistrer par-dessus, 3 minutes 20)

La démonstration est filmée sans son. Voici le texte à lire, découpé selon ce que l'écran montre.
La question posée à chaque niveau est la même : gravité de CVE-2024-26297 et versions affectées.

**Carton de titre (0:00 à 0:08)**

"Une vulnérabilité publiée cette année, un modèle entraîné avant : il ne peut pas la connaître. Ce projet mesure ce que chaque brique ajoute pour répondre quand même."

**Écran d'accueil (0:08 à 0:16)**

"Le corpus, ce sont 76 432 avis CVE publiés en 2024 et 2025 par la NVD, la base tenue par le NIST. Quatre niveaux, un seul jeu de quarante cas, figé avant la première mesure."

**N1 (0:16 à 0:35)**

"Niveau 1 : une recherche hybride. BM25, écrit à la main, classe les fiches par mots-clés. Les vecteurs attrapent les reformulations, et une fusion RRF combine les deux listes. Le modèle reçoit les cinq meilleures fiches et doit les citer. Ici, ClearPass, gravité haute, 7,2, et les versions corrigées 6.9.13, 6.10.8 et 6.11.6."

**N0 (0:35 à 0:56)**

"Niveau 0 : le même modèle, sans fiche. Même question. Il répond qu'il ne sait pas. Sur les quarante cas, il n'obtient que dix-huit pour cent, et presque uniquement en refusant."

**N3 (0:56 à 1:25)**

"Niveau 3 : les dix fiches candidates passent par un second modèle, qui garde les trois plus pertinentes. La réponse est la même, et sur la mesure, l'exactitude ne bouge pas : quand la bonne fiche est déjà là, mieux classer ne fait pas mieux répondre."

**N2 (1:25 à 2:10)**

"Niveau 2 : un agent. Il choisit ses outils seul. Il lit la fiche, vérifie les versions, puis décide d'envoyer une alerte. L'alerte est irréversible : le système s'arrête et demande l'autorisation. Je refuse, et l'agent en tient compte sans la relancer."

**Slide de résultats (2:10 à 3:20)**

"Ce que l'on retient. La recherche fait l'essentiel du travail : de dix-huit à quatre-vingt-huit pour cent d'exactitude, pour deux cent cinquante-six micro-dollars par demande. L'agent monte à quatre-vingt-quinze pour cent, mais il répond en vingt-six secondes au lieu de sept, et il refuse moins souvent à bon escient. Le reclassement, lui, n'apporte rien de mesurable. Le choix n'est donc pas celui du meilleur score, mais de ce que l'on accepte de payer."
