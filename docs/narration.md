# Narration de la vidéo (environ 4 minutes)

La démonstration est filmée sans son, puis la voix est synthétisée localement avec XTTS-v2
(`docs/voiceover.py`, voix intégrée « Damien Black », vitesse 0,9). Le texte ci-dessous est
lu paragraphe par paragraphe ; `docs/record_video.py` tient chaque scène le temps de sa phrase
et `docs/mux_video.py` place les fichiers audio sur les instants réels du tournage.
La question posée à chaque niveau est la même : gravité de CVE-2024-26297 et versions affectées.

**Carton de titre**

"Une vulnérabilité publiée cette année, un modèle entraîné avant : il ne peut pas la connaître. Ce projet mesure ce que chaque brique ajoute pour répondre quand même. Quatre systèmes, un seul jeu de test, et un protocole figé avant la première mesure."

**Écran d'accueil**

"Le corpus, ce sont soixante-seize mille quatre cent trente-deux avis CVE publiés en 2024 et 2025 par la NVD, la base tenue par le NIST. Quarante questions, figées avant le premier essai, avec la réponse vérifiée dans la source. Trois essais par question, pour que le hasard ne décide pas du classement. Un seul changement entre deux niveaux, et les résultats comparés question par question."

**N1**

"Niveau 1 : une recherche hybride. BM25, écrit à la main, classe les fiches par mots-clés. Les vecteurs attrapent les reformulations, et une fusion RRF combine les deux listes. Le modèle reçoit les cinq meilleures fiches et doit les citer. Ici, ClearPass, gravité haute, sept virgule deux, et les versions corrigées six point neuf point treize, six point dix point huit et six point onze point six. Le juge qui note ces réponses appartient à une autre famille de modèles que celui qui répond."

**N0**

"Niveau 0 : le même modèle, sans aucune fiche. Même question. Il répond qu'il ne sait pas. Sur les quarante cas, dix-huit pour cent seulement, et presque uniquement en refusant. Il ne connaît pas ces vulnérabilités, et rien ne l'aide à les deviner. Ce point de départ est ce qui donne du sens à la suite."

**N3**

"Niveau 3 : les dix fiches candidates passent par un second modèle, qui garde les trois plus pertinentes. La réponse est la même, et l'exactitude ne bouge pas. C'est logique : la bonne fiche était déjà dans les dix, donc mieux classer ne fait pas mieux répondre. Le reclassement coûte des jetons et de la latence pour rien, et c'est une conclusion utile : une brique ajoutée ne sert que si la métrique qu'elle vise est dégradée au départ."

**N2**

"Niveau 2 : un agent. Il choisit ses outils seul. Il cherche, lit la fiche, vérifie les versions, puis décide d'envoyer une alerte. L'alerte est irréversible : le système s'arrête et demande l'autorisation. Je refuse, et l'agent en tient compte sans la relancer. Sur les cent vingt essais, quatre réponses restent fausses, mais chaque réponse citée s'appuie sur une fiche réelle, ce qui n'était pas garanti au niveau précédent."

**Slide de résultats**

"Ce que l'on retient. La recherche fait l'essentiel : de dix-huit à quatre-vingt-huit pour cent d'exactitude, pour deux cent cinquante-six micro-dollars par demande. L'agent monte à quatre-vingt-quinze pour cent, mais il répond en vingt-six secondes au lieu de sept, et il refuse moins souvent à bon escient. Le reclassement, lui, n'apporte rien de mesurable. Une erreur mérite d'être dite : interrogé sur une CVE qui n'existe pas, le niveau 1 a inventé une fiche et son score. La recherche trouve, elle ne vérifie pas l'existence. Les limites sont claires : deux ans de corpus, quarante cas, et un juge qui se trompe parfois. Le choix final n'est donc pas celui du meilleur score, mais de ce que l'on accepte de payer : sept secondes et un quart de dollar par demande pour un assistant de veille, ou vingt-six secondes pour une réponse qui engage une action."
