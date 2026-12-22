# UniGuide — orientation universitaire (Tunisie, guide 2026)

## Lancer
```bash
pip install -r requirements.txt
streamlit run app.py
```
Optionnel : `UNIGUIDE_ADMIN_EMAIL=vous@mail.tn streamlit run app.py` — le compte créé avec cet email devient administrateur.

## Contenu
| Fichier | Rôle |
|---|---|
| `app.py` | Interface Streamlit (10 pages + administration) |
| `ui.py` | Style « Cap » et composants HTML (cartes, jauge, barres, tableau comparatif) |
| `core/catalog.py` | Chargement, recherche et filtres du catalogue |
| `core/scoring.py` | Calcul du score FG, formules versionnées (`data/formules.json`) |
| `core/recommender.py` | Questionnaire, filtrage 2 phases, pertinence (45/25/20/10), chances |
| `core/db.py` | SQLite : comptes (PBKDF2 + verrouillage), dossier, historique, vœux, messages |
| `data/formations.json` | 722 filières / 2 830 scores extraits du guide 2026 (24 villes, 12 universités + ISET) |
| `tools/parse_sd.py`, `tools/build_catalog.py` | Régénèrent le catalogue depuis le PDF |
| `tests/test_core.py` | 9 tests (`python -m pytest tests`) |

## Points à valider
* **Coefficients du score** (`data/formules.json`) : estimation pédagogique, à vérifier avec le guide officiel et à corriger via Administration → Formules.
  Le dernier orienté du guide inclut parfois une matière spécifique (T = FG + FS) : champ FS dans « Mon dossier ».
* **Le PDF ne liste que les filières saturées** : une filière absente n'est pas absente de Tunisie, elle n'a pas atteint sa capacité en 2026.
* Traductions françaises des 171 intitulés et des établissements : faites automatiquement, à relire.
* Un conseiller voit tous les messages (le cahier prévoit une affectation élève↔conseiller : évolution possible).

## Mise à jour du catalogue
```bash
python tools/parse_sd.py nouveau_guide.pdf data/formations_raw.json
python tools/build_catalog.py
```
