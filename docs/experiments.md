# Journal des expériences

Score public = moyenne sur 16 jeux, dont les 4 jeux d'exemple (≈ 1 grâce aux solveurs scriptés).
Moyenne sur les 12 jeux cachés ≈ (16 × score − 4) / 12. Le classement final ne porte que sur des jeux cachés.

| Date | Version | Changement | Score public | ≈ jeux cachés |
|---|---|---|---|---|
| 2026-12-05 | référence (notebook public, inchangé) | — | 0,350 | 0,133 |
| — | même code, soumis par son auteur | — | 0,399 et 0,415 | 0,199 et 0,220 |
| 2026-12-06 | A : coach glouton (cellule ajoutée au notebook public) | échantillonnage du coach : température 0,6 → 0 | 0,341 | 0,121 |
| à soumettre | A, même version resoumise | test de reproductibilité | | |

## A : coach glouton
Hypothèse : le même code a donné 0,350, 0,399 et 0,415. Le coach, qui pilote seul les jeux au tour par tour
et écrit les contrôleurs, échantillonne à température 0,6 : la même situation donne des conseils différents
d'une exécution à l'autre. En glouton, il donne toujours le même conseil.
Ce qu'on mesure en le soumettant deux fois :
1. l'écart entre les deux scores (si < 0,01, on a un instrument de mesure fiable pour la suite) ;
2. le niveau moyen par rapport aux trois scores de référence (0,350 / 0,399 / 0,415).
Risque : un raisonnement glouton peut tourner en boucle ; le code a déjà un repli (réponse sans réflexion)
quand le raisonnement atteint sa limite de longueur.
