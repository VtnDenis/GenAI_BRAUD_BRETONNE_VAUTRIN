# Narration de la vidéo (environ 4 minutes)

La démonstration est filmée sans son, puis la voix est synthétisée localement avec XTTS-v2
(`docs/voiceover.py`, voix intégrée « Damien Black »). Chaque phrase est synthétisée
séparément, avec une vitesse et une hauteur légèrement variables et une respiration entre
les phrases : c'est ce qui casse la monotonie d'une lecture continue.
`docs/record_video.py` tient chaque scène le temps de sa phrase et `docs/mux_video.py`
place les fichiers audio sur les instants réels du tournage.

**Carton de titre**

"Voici une faille publiée en deux mille vingt-cinq. Le modèle qui va répondre a été entraîné bien avant. Il ne peut pas la connaître. Alors comment lui faire dire la vérité, sans qu'il l'invente ? Quatre systèmes, un seul jeu de test, et un protocole figé avant la première mesure."

**Écran d'accueil**

"Le corpus, ce sont soixante-seize mille quatre cent trente-deux avis CVE, publiés en 2024 et 2025 par la NVD, la base tenue par le NIST. Chaque avis donne la gravité, les versions touchées, la date. Quarante questions, écrites avant le premier essai, et la réponse attendue lue dans la source. Jamais écrite par un modèle. Trois essais par question, pour que le hasard ne décide pas du classement. Un seul changement entre deux niveaux. Et ce qu'on mesure, ce n'est pas seulement la qualité : c'est aussi le temps et le coût."

**N1**

"Premier système : la recherche. La question arrive en français, les fiches sont en anglais. Alors on cherche de deux façons. BM25 compare les mots. Les vecteurs comparent le sens. Une fusion RRF range les deux listes en une seule. Les cinq meilleures fiches partent au modèle, avec l'ordre de citer. Regardez la réponse. Gravité haute, sept virgule deux. Versions corrigées, six point neuf point treize. Et entre crochets, la fiche d'où vient chaque affirmation. C'est vérifiable en trois secondes."

**N0**

"Le même modèle, sans rien. Même question. Il répond : je ne sais pas. Il aurait pu inventer un score, une version, une date. Il ne le fait pas. Sur quarante questions, il n'en réussit qu'une sur cinq. Mais il refuse correctement les dix questions sans réponse : celles dont l'information n'existe pas. Il ne connaît pas ces failles, elles sont trop récentes."

**N3**

"Troisième idée : reclasser. On demande dix fiches, un second modèle les relit et garde les trois plus pertinentes. Et là, surprise. Aucun gain. La recherche plaçait déjà la bonne fiche en tête. Le filtre peut même en écarter une bonne. Un étage de plus, deux tiers plus cher, et zéro point de plus."

**N2**

"Deuxième système, et le plus intéressant : un agent. On lui donne des outils. Chercher. Lire une fiche. Vérifier une version. Envoyer une alerte. Il choisit lui-même, une action par tour. Regardez. Il lit la fiche. Il vérifie la version. Puis il veut envoyer l'alerte. Et là, le système s'arrête. Autoriser, ou refuser ? Rien ne part sans un clic humain. C'est la seule action irréversible du système, donc le seul endroit où on demande. Six points de mieux que la recherche. Mais quatre fois plus lent : vingt-six secondes, contre sept."

**Résultats**

"Le tableau. À gauche la qualité, à droite le coût. Le modèle seul : dix-sept pour cent. La recherche : quatre-vingt-huit. L'agent : quatre-vingt-quinze. Le reclassement : quatre-vingt-huit, comme la recherche. Deux briques utiles, donc, et une qui ne paie pas. Restent les limites, parce qu'il y en a. Le corpus s'arrête au trente novembre : une faille publiée après n'existe pas pour le système. Les fiches sont en anglais, les questions en français, et une table de soixante mots ne remplace pas une traduction. Enfin, le juge est un modèle : le verdict est calculé sur ses constats, mais ses constats peuvent se tromper. Ce qu'on retient ? Chercher fait l'essentiel du travail. L'agent ajoute la sûreté du geste, pas la précision. Et le troisième étage, il faut savoir le retirer quand il ne rapporte rien. Merci."
