# Agent pour la compétition Kaggle « Generalist Gaming Agent »

Un seul agent hors ligne joue à 32 jeux web en temps réel (4 jeux d'exemple publics, 28 cachés) à partir de captures d'écran et d'un court texte qui décrit le but et les commandes. Le score de chaque jeu va de 0 (pas mieux que de ne rien faire) à 1 (niveau d'un humain de référence). Le classement final est la moyenne sur 16 jeux cachés.
Compétition : https://www.kaggle.com/competitions/generalist-gaming-agent

## Organisation du dépôt

| Chemin | Contenu |
|---|---|
| `gga_agent/` | L'agent : `policy.py` (classe `Agent` chargée par le serveur), `backend.py` (modèle), `vision.py` (recadrage du jeu, détection de changement), `prompts.py` |
| `notebooks/build.py` | Génère `notebooks/gga_submission.ipynb` à partir de `gga_agent/` |
| `notebooks/gga_submission.ipynb` | Le notebook à soumettre sur Kaggle (généré, ne pas modifier à la main) |
| `tests/` | Tests sans GPU, avec un faux modèle |
| `docs/findings.md` | Ce qu'on sait de la compétition et des notebooks publics |

## Développer

```bash
pip install pillow numpy pytest
python -m pytest -q
python notebooks/build.py      # après chaque modification de gga_agent/
```

## Soumettre (à faire par le titulaire du compte Kaggle)

1. Accepter les règles de la compétition (« Join Competition »).
2. Créer un notebook Kaggle à partir de `notebooks/gga_submission.ipynb` (File > Import Notebook).
3. Ajouter en entrée : les données de la compétition et le modèle `gemma-4-31b-it-qat-w4a16-ct`. Accélérateur : RTX Pro 6000. Internet : désactivé.
4. « Save & Run All », puis « Submit to Competition » depuis la version enregistrée. Le score arrive environ 6 h plus tard.

5 soumissions par jour maximum. Le score public varie d'environ 0,01 d'une exécution à l'autre pour un même code.
