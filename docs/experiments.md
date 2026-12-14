# Journal des expériences

Score public = moyenne sur 16 jeux, dont les 4 jeux d'exemple (≈ 1 grâce aux solveurs scriptés).
Moyenne sur les 12 jeux cachés ≈ (16 × score − 4) / 12. Le classement final ne porte que sur des jeux cachés.

| Date | Version | Changement | Score public | ≈ jeux cachés |
|---|---|---|---|---|
| 2026-12-05 | référence (notebook public, inchangé) | — | 0,350 | 0,133 |
| — | même code, soumis par son auteur | — | 0,399 et 0,415 | 0,199 et 0,220 |
| 2026-12-06 | A : coach glouton (cellule ajoutée au notebook public) | échantillonnage du coach : température 0,6 → 0 | 0,341 | 0,121 |
| 2026-12-07 | A, même version resoumise | test de reproductibilité | 0,370 | 0,160 |
| 2026-12-07 | A, 3e lecture | — | 0,327 | 0,103 |
| 2026-12-07 | base ozertuu « GGA Agent 0.429+ » v21 (fork inchangé) | autre notebook public (affiché 0,429) | 0,360 | 0,147 |
| 2026-12-08 | base ozertuu, 2e lecture | — | 0,366 | 0,155 |
| 2026-12-08 | B : images 768 px (base ozertuu) | `IMG_SIDE` 1024 → 768 | 0,367 | 0,156 |
| 2026-12-08 | B, 2e lecture | — | 0,367 | 0,156 |
| 2026-12-09 | C : coach 800 jetons (base B) | `COACH_THINK` 2000 → 800 | 0,368 | 0,157 |
| 2026-12-09 | C, 2e lecture | — | 0,350 | 0,133 |
| 2026-12-13 | D : arrêt « écran figé » après 5 s (base B) | `CTL_STILL` 8 → 25 (Bench 8 : +0,054 ± 0,038) | **0,343** | Plus bas que B (0,367 / 0,367) de −0,024, dans le bruit (±0,03). Le gain du banc (+0,054) ne se retrouve pas sur le classement. |

## A : coach glouton
Hypothèse : le même code a donné 0,350, 0,399 et 0,415. Le coach, qui pilote seul les jeux au tour par tour
et écrit les contrôleurs, échantillonne à température 0,6 : la même situation donne des conseils différents
d'une exécution à l'autre. En glouton, il donne toujours le même conseil.
Ce qu'on mesure en le soumettant deux fois :
1. l'écart entre les deux scores (si < 0,01, on a un instrument de mesure fiable pour la suite) ;
2. le niveau moyen par rapport aux trois scores de référence (0,350 / 0,399 / 0,415).
Risque : un raisonnement glouton peut tourner en boucle ; le code a déjà un repli (réponse sans réflexion)
quand le raisonnement atteint sa limite de longueur.

Résultat (2 lectures) : 0,341 et 0,370, soit un écart de 0,029 pour un code identique. Le coach glouton ne rend pas
les résultats reproductibles : l'aléa vient surtout du minutage (réponses du modèle qui arrivent plus ou moins
tôt dans un jeu en temps réel). Moyenne A = 0,356 contre 0,350 pour la référence (une seule lecture) : neutre.
Conséquence : chaque idée doit être jugée sur la moyenne de 3 ou 4 soumissions.

Après 3 lectures : A = 0,341 / 0,370 / 0,327, moyenne 0,346, écart-type 0,022. Identique à la référence (0,350).

## Base ozertuu (notebook public affiché 0,429)
Fork inchangé de « GGA Agent 0.429+ » (ozertuu, version 21), deux lectures : 0,360 et 0,366, moyenne 0,363.
C'est 0,017 au-dessus de A (0,346) et les deux lectures dépassent la moyenne de A, mais l'écart reste
dans le bruit d'une lecture (±0,025). Le 0,429 affiché est un tirage favorable de l'auteur.
Décision : on garde ozertuu comme base pour la suite (meilleur niveau mesuré, pas de raison de revenir en arrière).

## B : images de 768 px (base ozertuu)
Hypothèse : l'auteur de la base a mesuré qu'un joueur parfait perd l'essentiel de son score dès 0,4 s de retard
(0,825 à 0 s, 0,259 à 0,4 s). La capture envoyée au modèle (acteur et coach) fait 1024 px de côté
(`IMG_SIDE`, utilisé par `_view` : recadrage sur la zone de jeu, agrandissement jusqu'à 448 px, puis réduction à
`IMG_SIDE`). À 768 px, environ 44 % de jetons d'image en moins, donc des réponses plus rapides.
Risque : détails fins perdus (petits objets, texte de l'interface).
Changement : une cellule `IMG_SIDE = 768` juste avant « 6. Submit » dans notre copie (umann3l/gga-agent-0-351, version 3).
À comparer à la base ozertuu : 0,360 / 0,366 (moyenne 0,363).

Résultat (2 lectures) : 0,367 et 0,367, moyenne 0,367 contre 0,363 pour la base. Neutre (+0,004, dans le bruit).
Des images plus petites ne coûtent rien, mais ne font pas gagner : la taille de l'image n'est pas ce qui ralentit
les réponses. On garde 768 (aussi bon, un peu moins cher) et on cherche ailleurs.

## C : coach qui réfléchit moins (base B)
Hypothèse : le serveur du modèle traite 2 requêtes à la fois (`MAXREQ=2`). Le coach, en arrière-plan, réfléchit
jusqu'à 2000 jetons (`COACH_THINK`) à chaque appel, pendant que l'acteur doit répondre en temps réel : les deux se
partagent le GPU. Avec 800 jetons, le coach occupe moins le GPU (l'acteur répond plus vite) et ses conseils arrivent
plus tôt, donc moins périmés. Risque : des plans moins bons dans les jeux au tour par tour, que le coach pilote seul.
Changement : `COACH_THINK = 800` ajouté à la cellule de B (umann3l/gga-agent-0-351, version 4).
À comparer à B : 0,367 / 0,367.

Résultat (2 lectures) : 0,368 et 0,350, moyenne 0,359 contre 0,367 pour B. Neutre ou légèrement négatif
(dans le bruit). On garde B (coach à 2000 jetons) comme base.

## Banc d'essai (décidé le 2026-12-10)
Le bruit d'une lecture du classement (±0,03) cache les petits gains. Le banc joue notre agent, en privé, sur les
jeux du dataset public alexchilton/gga-open-jam-games-test-set (25 jeux non triviaux avec score, 2 min chacun),
pendant l'exécution de sauvegarde d'un notebook Kaggle : aucune soumission utilisée.
- Code : `bench/bench_cell.py` (collé en une ligne, `bench/bench_cell_oneline.txt`, après la cellule « 6. Submit »).
- Le harnais charge un fichier agent dans un autre processus ; notre agent vit dans le notebook (modèle, coach),
  donc le fichier agent est un relais HTTP vers l'agent du notebook (testé en local sur off_line : 89 coups relayés).
- Notebook : umann3l/fork-of-gga-agent-0-351 (copie de B), version « Bench 1 - B x2 (noise) » : B joué deux fois
  pour mesurer le bruit du banc lui-même.

### Bench 1 : B joué deux fois (2026-12-10, ~2 h 08 de calcul)
| Passage | Moyenne (25 jeux, 2 min) |
|---|---|
| B_run1 | 0,653 |
| B_run2 | 0,745 |

- Même agent, écart de 0,09 entre deux passages : un passage du banc est aussi bruité qu'une lecture du classement.
- Écart-type par jeu entre passages ≈ 0,25 ; écart-type d'une moyenne d'un passage ≈ 0,05.
- 11 jeux donnent le même score aux deux passages (souvent 1,0 ou 0,0) : ils n'apportent aucune information.
- Le bruit vient surtout de jeux en tout-ou-rien (backspace_figadore, super_section : 0 puis 1).
- Conclusion : le banc fonctionne, mais il faut le rendre plus précis avant de juger des idées :
  garder les ~14 jeux informatifs, jouer A et B en alternance dans la même exécution, plusieurs passages chacun.

### Bench 2 (lancé le 2026-12-10 ~11:58 UTC) : COACH_THINK 2000 (A) contre 800 (B)
- 15 jeux informatifs (les 10 jeux identiques au Bench 1 sont retirés), 2 min par jeu.
- Ordre des passages ABBAABBA (compense une dérive pendant l'exécution), 4 passages par variante.
- Sortie : moyenne A, moyenne B, écart B-A et son erreur type sur les 4 paires de passages.
- Choix de C (800) : le classement l'a jugé neutre (0,359 contre 0,367) ; on calibre le banc sur un cas connu.

Résultat Bench 2 (4 h 47 de jeu) :
| Passage | A1 | B1 | B2 | A2 | A3 | B3 | B4 | A4 |
|---|---|---|---|---|---|---|---|---|
| Moyenne | 0,638 | 0,598 | 0,669 | 0,667 | 0,690 | 0,576 | 0,633 | 0,634 |

- A (2000) 0,657 ; B (800) 0,619 ; B-A = -0,038, erreur type 0,027 (1,4 erreur type : tendance, pas une preuve).
- Même sens que le classement (C : 0,359 contre 0,367). Le banc penche du bon côté sur le cas connu.
- Bruit d'un passage de 15 jeux ≈ 0,03 (au lieu de 0,05 au Bench 1) ; un run de 4 paires sépare des écarts d'environ 0,06 ou plus.
- Plus grosses pertes avec 800 : falling_down (0,42 → 0,00), super_section (1,00 → 0,75), pulse (0,98 → 0,86).

### Bench 3 (lancé le 2026-12-10 ~17:15 UTC) : COACH_THINK 2000 (A) contre 3500 (B)
- Même protocole que le Bench 2 (15 jeux, ABBAABBA). Hypothèse : moins de réflexion nuit, donc plus pourrait aider.

Résultat Bench 3 (4 h 45 de jeu) :
| Passage | A1 | B1 | B2 | A2 | A3 | B3 | B4 | A4 |
|---|---|---|---|---|---|---|---|---|
| Moyenne | 0,735 | 0,727 | 0,609 | 0,699 | 0,587 | 0,694 | 0,733 | 0,619 |

- A (2000) 0,660 ; B (3500) 0,691 ; B-A = +0,031, erreur type 0,049 : pas concluant.
- La moyenne de A est stable d'un run à l'autre (0,657 au Bench 2, 0,660 au Bench 3), mais les passages varient de 0,59 à 0,74.
- Plus gros gains avec 3500 : pulse (0,56 → 0,98), reverse_ground_battle (0,49 → 0,75), bridge_the_gap (0,42 → 0,67) ; pertes : captain_katamov (0,78 → 0,42), lazer_car (0,77 → 0,54).
- Tendance cohérente avec le Bench 2 (plus de réflexion = mieux), à confirmer avec un 2e run identique avant toute soumission.

### Bench 4 (lancé le 2026-12-11 ~11:00 UTC) : répétition du Bench 3 (2000 contre 3500)
| Passage | A1 | B1 | B2 | A2 | A3 | B3 | B4 | A4 |
|---|---|---|---|---|---|---|---|---|
| Moyenne | 0,654 | 0,716 | 0,664 | 0,662 | 0,652 | 0,657 | 0,577 | 0,675 |

- A (2000) 0,661 ; B (3500) 0,653 ; B-A = -0,007 (erreur type 0,033).
- Bench 3 + Bench 4 (8 paires) : B-A = +0,012, erreur type 0,028 : aucun effet mesurable. On garde 2000, pas de soumission.
- A est très stable sur 3 runs (0,657 / 0,660 / 0,661) : le banc mesure bien le niveau moyen.
- Conclusion : le réglage de la réflexion du coach est épuisé (800 nuit un peu, au-delà de 2000 rien ne change).

## Diagnostic des jeux ratés (lancé le 2026-12-11 ~16:30 UTC)
`run_diag` joue chaque jeu une fois et garde, par jeu, une capture tous les 10 coups, toutes les actions et la
description du jeu dans /kaggle/working/diag/<jeu>/, plus une planche contact <jeu>.png.
Jeux : falling_down, glitched_15, terraform, hyperspace, sopwith_back (Notebook version 5 « Diag 1 »).

### Résultats du diagnostic (2 min par jeu)
Scores : falling_down 0,00 ; glitched_15 0,25 ; terraform 0,05 ; hyperspace 0,11 ; sopwith_back 0,57.
Chaque jeu reçoit dans `obs.info` une description et des contrôles en clair (ex. « The game starts at once »,
« Space resets », « after GAME OVER click anywhere to restart »). L'agent ne s'en sert pas assez.

1. **Étape de départ aveugle (~10 s, 50 coups)** : l'agent clique une grille de points et presse Space/Enter,
   même quand les contrôles disent que le jeu démarre tout seul. Dans glitched_15, Space *réinitialise* le puzzle
   (pressé aux coups 2 et 32) ; dans falling_down, cliquer fait sauter le héros.
2. **Jeux au tour par tour : un coup toutes les ~20 s** : glitched_15 (taquin) passe les coups 108 à 537 (86 s
   sur 120) presque sans rien faire : environ 100 « skip » puis un clic, en boucle. Chaque coup attend une réponse
   du coach (~16 s avec 2000 jetons de réflexion).
3. **Pas de relance après GAME OVER** : dans falling_down, le héros disparaît vers 20 s ; ensuite l'agent bouge la
   souris et attend, mais ne clique presque jamais, alors que les contrôles disent « click anywhere to restart ».
4. **hyperspace** : clics en rafale (chaque clic change d'espace), donc un comportement presque aléatoire.

Pistes de correction de fond, par ordre coût/gain :
- A. Lire `info['controls']` : sauter l'étape de départ si le jeu démarre seul, ne jamais presser une touche
  décrite comme reset/aide, et appliquer l'action de relance décrite après un écran figé sans joueur.
- B. Coach au tour par tour : demander plusieurs coups par réponse et les jouer à la suite.

### Bench 5 (lancé le 2026-12-11 ~17:35 UTC) : correction A « lire les contrôles » désactivée (A) / activée (B)
- Code : `patches/rules_fix.py` (cellule ajoutée après `IMG_SIDE = 768`, avant « 6. Submit » ; interrupteur `RULES_FIX`).
- Départ : pas de sondes à l'aveugle avant 15 s si les contrôles disent que le jeu démarre seul ; les touches liées
  à reset / aide / pause / menu sont retirées des candidats de départ.
- Relance : si les contrôles disent comment recommencer, on le fait quand le coach lit un écran de fin / menu et que
  l'écran est figé 2 s (ou, pour une relance au clic, figé 6 s).
- Testé en local sur des textes de contrôles réels (falling_down, glitched_15, jeux d'exemple) et avec un faux agent.
| Passage | A1 | B1 | B2 | A2 | A3 | B3 | B4 | A4 |
|---|---|---|---|---|---|---|---|---|
| Moyenne | 0,665 | 0,634 | 0,635 | 0,649 | 0,599 | 0,636 | 0,651 | 0,674 |

- Sans correction 0,647 ; avec 0,639 ; B-A = -0,008, erreur type 0,015 : pas de gain mesurable.
- Les jeux visés ne s'améliorent pas (falling_down 0,28 → 0,03 ; glitched_15 0,25 → 0,06 ; terraform 0,45 → 0,14),
  d'autres montent (pulse 0,59 → 1,00 ; reverse_ground_battle 0,54 → 0,80). Par jeu, 4 passages restent très bruités.
- Décision : on n'adopte pas la correction A (RULES_FIX = False par défaut pour la suite), pas de soumission.

### Bench 6 (lancé le 2026-12-11 ~23:15 UTC) : correction B « enchaîner 3 à 8 coups au tour par tour » off (A) / on (B)
- Code : `patches/turns_fix.py` (cellule après celle de la correction A ; RULES_FIX = False dans les deux variantes).
| Passage | A1 | B1 | B2 | A2 | A3 | B3 | B4 | A4 |
|---|---|---|---|---|---|---|---|---|
| Moyenne | 0,702 | 0,625 | 0,552 | 0,657 | 0,644 | 0,772 | 0,659 | 0,716 |

- Sans 0,680 ; avec 0,652 ; B-A = -0,028, erreur type 0,053 : pas concluant.
- Le jeu visé progresse nettement (glitched_15 0,06 → 0,50 ; terraform 0,18 → 0,38), mais d'autres baissent
  (super_section 0,99 → 0,50 ; reverse_ground_battle 0,66 → 0,38) : bruit ou effet de bord du prompt.
- Bilan des Benchs 2 à 6 : aucun réglage ni correctif ciblé ne déplace la moyenne de plus que le bruit (≈ 0,03-0,05).

## Étude des meilleures équipes (12-12)

Sources : classement public, liste des notebooks publics triés par score, discussions 766900, 765426, 764170.

- Classement public : 1er 0,588 (45 soumissions), puis 0,505, 0,494, 0,490, 0,484. Du 15e au 50e rang : 0,42 à 0,44.
- Tous les notebooks publics plafonnent entre 0,39 et 0,43, et tous reprennent la même base (coach + acteur Qwen).
  Un notebook public montre que le même code obtient entre 0,332 et 0,409 selon les soumissions.
  Une autre équipe a soumis deux fois le même code : 0,406 puis 0,371.
  Notre 0,370 est donc dans la fourchette normale de la base. Le 0,429 de la base est un bon tirage.
- Comme le classement garde la meilleure soumission, beaucoup des scores autour de 0,43 viennent de la chance.
- Discussion 766900 (Alice Huang, maintenant 11e à 0,452) :
  - Au-delà de 0,36, le frein principal n'est pas le manque de règles par jeu. C'est l'instabilité de la boucle de contrôle.
  - Leur pile : acteur rapide + coach qui réfléchit + « contrôleur pixel à 20 Hz » écrit par le coach.
    Le coach génère du code de contrôle, qui joue seul à 20 Hz.
  - Ils tiennent un registre des performances de chaque contrôleur généré, et reviennent au meilleur si le nouveau stagne.
  - Un budget de réflexion plus bas (1500) a coupé le code des contrôleurs et fait baisser le score (0,374).
    Ils gardent au moins 2400 jetons pour la découverte et 1200 en croisière.
  - Ils valident chaque changement sur des parties appariées avant de soumettre, comme notre banc.
- Lumine2 (modèle entraîné sur des actions humaines) : résultats décevants sans réentraînement, selon plusieurs participants.
- L'organisateur rappelle qu'un humain qui n'a pas lu les règles joue bien en 10 min : l'adaptation en ligne est le cœur de l'épreuve.

### Piste retenue : un contrôleur écrit par le coach

Notre diagnostic (Diag 1) montrait que le mode tour par tour ne joue qu'environ 1 coup toutes les 20 s,
et que l'acteur réagit lentement. Un petit programme Python, écrit par le coach à partir de ce qu'il voit
(positions d'objets, couleurs, score), peut jouer toutes les 200 ms sans attendre le modèle.
Le coach le corrige ensuite toutes les ~15 s, et on garde le meilleur contrôleur selon le score affiché.
C'est un changement de structure, pas un réglage. On le testera sur le banc avant toute soumission.

## Bench 7 (12-12) : protections du contrôleur (ctl_fix) sans / avec

- Sans 0,647 ; avec 0,663 ; B-A = +0,016, erreur type 0,020 (4 paires, écarts par passe 0,003 / 0,054 / -0,035 / 0,042).
  Légèrement positif mais dans le bruit.
- Statistiques du contrôleur (ctl_report, 120 parties) :
  - Le contrôleur écrit par le coach joue déjà beaucoup : souvent 70 à 95 % du temps dans les jeux d'action.
  - **Aucun arrêt pour « scene change »** sur les 120 parties : la relance après un flash ne s'est donc jamais déclenchée.
    Les arrêts viennent surtout de « frozen screen » (écran figé 1,6 s) et « the coach said none ».
  - Le coach n'a utilisé « restore » qu'une fois.
  - Conclusion : ce banc a surtout mesuré du bruit. Le défaut visé n'existe pas sur ces jeux.
- Le même jeu passe d'une passe à l'autre de 0 % à 90 % de contrôleur, et son score varie énormément
  (captain_katamov 0,03 à 1,00 ; terraform 0,00 à 0,66). Ce hasard pèse plus que tous nos correctifs.
- Avec / sans contrôleur actif (≥ 30 % du temps) : terraform 0,54 / 0,13, lovely_drive 0,70 / 0,54, starship_toggle 0,81 / 0,50,
  mais lazer_car 0,67 / 1,00 et pulse 0,86 / 1,00. Pas de règle simple.
- Jeux faibles où se trouve la marge : falling_down 0,16, glitched_15 0,19, captain_katamov 0,48, reverse_ground_battle 0,49.

## Diag 2 (12-12) : bonnes et mauvaises parties de captain_katamov et terraform (4 fois chacun, 2 min)

Scores : captain_katamov 0,03 / 1,00 / 0,34 / 0,44 ; terraform 0,46 / 0,46 / 0,27 / 0,25.
Sorties : /kaggle/working/diag2/<jeu>_<n>/ (coach.txt = notes, journal du coach et événements du contrôleur).

- captain_katamov 0,03 : le coach a perdu ~50 s à chercher la touche pour relancer après GAME OVER
  (il croyait que Space et Enter ne marchaient pas ; les règles disent « attendre une seconde puis n'importe quelle touche »).
  Le joueur meurt ensuite à répétition (il fonce sur le virus). Aucun contrôleur.
- captain_katamov 1,00 : un contrôleur « va vers les blobs rouges et bombarde » a atteint 3200 points vers 57 s,
  puis la partie s'est effondrée (fin à 100). Le score retenu est donc le **meilleur score atteint**, pas le score final.
- terraform 0,46 : le coach trouve vite la bonne idée (faire tourner la planète par longues poussées gauche / droite)
  et l'habitabilité monte régulièrement (36 % à la fin). Il note que les alertes « l'action n'a rien changé » sont fausses.
- terraform 0,25 : un clic sur « Restart » a remis la partie à zéro et rouvert le menu de difficulté.
  Surtout, ses contrôleurs ont été arrêtés pour « frozen screen » après 1,8 s (9 appels) : la planète qui tourne
  change trop peu de pixels pour notre détecteur d'écran figé.

Conclusions :
1. Sur 2 min, le temps pour comprendre le jeu domine. Sur les vraies parties de 10 min, il pèse moins.
2. Une action destructrice (Restart) peut effacer des minutes de progrès.
3. L'arrêt « frozen screen » (8 appels sans changement, soit 1,6 s) coupe les contrôleurs dans les jeux lents.
   C'était déjà la première cause d'arrêt dans le Bench 7. Piste suivante : n'arrêter qu'après ~5 s d'écran figé.

## Bench 8 (12-12/13) : arrêt « frozen screen » après 1,6 s (CTL_STILL=8) ou 5 s (CTL_STILL=25)

- A (1,6 s) 0,592 ; B (5 s) 0,646 ; B-A = +0,054, erreur type 0,038 (écarts par passe -0,038 / 0,125 / 0,021 / 0,108).
  Prometteur mais pas concluant (1,4 erreur type).
- Arrêts « frozen screen » : 42 (A) contre 21 (B) sur 60 parties chacun ; part du contrôleur 56 % contre 57 %.
  La correction fait bien ce qu'elle doit.
- Attention : A est anormalement bas cette fois (0,592 contre ~0,65 dans les Benchs 2-7 ; A2 a un 0 sur super_section,
  A4 0,53). B (0,646) est au niveau habituel de la base. Une partie de l'écart vient sans doute du hasard.
- Décision proposée : répéter le banc avant d'adopter.

## Bench 9 (13-14/12) : correctif « relance » (restart_fix) sans (A) / avec (B), CTL_STILL=25 dans les deux

- Code : `patches/restart_fix.py` (cellule après ctl_fix ; interrupteur `restart_fix(on)`).
  1. Consigne au coach : réessayer la touche de relance (beaucoup de jeux ignorent les touches 1-2 s après GAME OVER),
     ne jamais cliquer Restart / Reset / New game / Menu pendant une partie.
  2. Sondes de relance : quand le coach lit un écran de fin / menu depuis 2,5 s, une touche toutes les 1,2 s
     (touche des contrôles, Space, Enter, clic au centre, r, ...), au plus 10 par lecture.
  3. L'acteur ne voit plus les phrases du coach sur restart / reset / new game tant que la partie tourne.
| Passage | A1 | B1 | B2 | A2 | A3 | B3 | B4 | A4 |
|---|---|---|---|---|---|---|---|---|
| Moyenne | 0,666 | 0,584 | 0,546 | 0,643 | 0,640 | 0,651 | 0,638 | 0,574 |

- Sans 0,631 ; avec 0,605 ; B-A = -0,026, erreur type 0,038 (écarts par passe -0,082 / -0,097 / 0,011 / 0,064) : pas de gain.
- Jeux visés : captain_katamov 0,45 → 0,35 ; terraform 0,31 → 0,22 ; falling_down 0,27 → 0,18. Aucun ne progresse.
- 374 sondes envoyées, seulement 4 relances détectées : les sondes partent surtout sur des menus ou des lectures
  périmées du coach, sans effet utile (et elles remplacent des coups de l'acteur).
- Décision : on n'adopte pas restart_fix, pas de soumission.
