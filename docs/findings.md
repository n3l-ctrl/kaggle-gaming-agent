# Ce qu'on sait (relevé du 5 décembre 2026)

## Règles utiles
- 32 jeux, 10 genres, 10 minutes de jeu chacun, 20 images/s, un point de décision toutes les 200 ms. Le jeu n'attend pas l'agent.
- Une réponse qui arrive en retard s'applique au point de décision suivant. Toute réponse autre que `skip` remplace les entrées en cours. `sequence` permet de programmer jusqu'à 200 étapes qui s'exécutent pendant que le modèle réfléchit.
- Démarrage (serveur de modèle et `Agent.__init__` inclus) en 15 min maximum. Chaque décision en 90 s maximum.
- Notebook de 9 h maximum, sans internet, GPU RTX Pro 6000 de 96 Go. Les modèles publics sont autorisés.
- Classement public : 16 jeux, dont les 4 jeux d'exemple. Classement privé (final) : les 16 autres, **aucun jeu d'exemple**.
- Dates : acceptation des règles et fusions d'équipe avant le 22 février 2027, soumission finale le 1er mars 2027.

## Leçons des notebooks publics
- Starter officiel Gemma 4 31B : environ 0,09 à 0,14 sur le classement public.
- Le peloton à 0,38–0,40 vient d'un empilement public : Qwen3.8-Flash-Next (MoE de 125B, 6B actifs) servi par SGLang (fork « Pennyroyal ») avec décodage spéculatif. Il combine un « acteur » rapide (~0,3 s) qui répond en programmes `sequence`, un « coach » en arrière-plan qui tient des notes sur le jeu, une étape de démarrage scriptée qui passe les écrans titres, et des solveurs scriptés pour les 4 jeux d'exemple.
- **Les solveurs des jeux d'exemple gonflent le score public mais ne valent rien sur le classement final.** Pour comparer des versions, il faut regarder l'effet sur les jeux cachés.
- La latence coûte très cher : un joueur parfait scripté sur un jeu d'exemple passe de 0,83 à 0,26 avec 0,4 s de retard, et à 0,12 avec 1,25 s.
- Un modèle plus petit et plus rapide (Gemma 26B-A4B) a fait moins bien que le 31B : la compréhension compte autant que la vitesse.
- Pistes en cours chez les meilleurs : le coach écrit de petits contrôleurs Python en boucle fermée (couleur ou mouvement) qui jouent toutes les 200 ms entre deux réponses du modèle, d'après l'article AutoPILOT.

## Notre point de départ
`gga_agent/` reprend le starter officiel Gemma en version modulaire et testable, avec trois ajouts :
1. Recadrage sur la zone de jeu quand la page autour est d'une couleur unie, avec agrandissement jusqu'à 3×.
2. Retour visuel dans le prompt : l'écran a-t-il changé depuis l'action précédente ?
3. Si la réponse du modèle est inutilisable, on répète la dernière action qui a fait bouger l'écran au lieu de ne rien faire.

Prochaine étape : un backend Qwen3.8-Flash-Next / SGLang (serveur compatible OpenAI) et une architecture acteur + coach, mesurée sur les jeux cachés.
