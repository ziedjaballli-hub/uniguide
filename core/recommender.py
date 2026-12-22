"""Questionnaire d'intérêts + moteur de recommandation en deux phases (cahier §6).

Phase 1 : filtres obligatoires (série admise dans la filière, seuil réglementaire).
Phase 2 : classement par pertinence = 45 % intérêts + 25 % matières fortes + 20 % lieu + 10 % parcours.
Le score de pertinence n'est JAMAIS un score officiel d'admission et ne modifie pas l'éligibilité (RG08).
"""
from .catalog import VILLE_REGION, formations, score_ref

WEIGHTS = {"interets": 0.45, "matieres": 0.25, "geo": 0.20, "parcours": 0.10}

# ------------------------------------------------------------------ questionnaire
# chaque option -> points par domaine
QUESTIONS = [
    {"id": "activites", "multi": True, "titre": "Quelles activités vous plaisent ?",
     "options": {
         "Programmer, créer des applications": {"TECH": 3, "ING": 1},
         "Analyser des données, résoudre des problèmes logiques": {"TECH": 2, "SCI": 2, "ECO": 1},
         "Comprendre le corps humain, soigner, aider": {"SANTE": 3},
         "Travailler en laboratoire, expérimenter": {"SCI": 3, "SANTE": 1, "ENV": 1},
         "Concevoir, construire, tester des objets": {"ING": 3},
         "Organiser, gérer, entreprendre, vendre": {"ECO": 3},
         "Dessiner, créer des contenus, raconter": {"ARTS": 3},
         "Travailler avec la nature, l'agriculture, la mer": {"ENV": 3},
         "Enseigner, accompagner, aider les autres": {"EDU": 3},
         "Lire, écrire, apprendre des langues": {"LET": 3},
         "Débattre, défendre, comprendre les lois": {"DROIT": 3},
         "Pratiquer et encadrer le sport": {"SPORT": 3},
         "Voyager, accueillir, faire découvrir le patrimoine": {"TOUR": 3},
     }},
    {"id": "matieres", "multi": True, "titre": "Quelles matières préférez-vous ?",
     "options": {
         "Mathématiques": {"SCI": 2, "TECH": 2, "ING": 2, "ECO": 1},
         "Physique-Chimie": {"ING": 2, "SCI": 2},
         "SVT / Biologie": {"SANTE": 2, "SCI": 1, "ENV": 2},
         "Informatique / Algorithmique": {"TECH": 3},
         "Technologie": {"ING": 3},
         "Économie / Gestion": {"ECO": 3},
         "Langues (arabe, français, anglais)": {"LET": 3, "TOUR": 1},
         "Histoire-Géographie": {"LET": 2, "TOUR": 2, "DROIT": 1},
         "Philosophie": {"LET": 2, "EDU": 1, "DROIT": 1},
         "Arts / Dessin / Musique": {"ARTS": 3},
         "Sport": {"SPORT": 3},
     }},
    {"id": "cadre", "multi": False, "titre": "Dans quel cadre aimeriez-vous travailler ?",
     "options": {
         "Hôpital ou laboratoire": {"SANTE": 3, "SCI": 2},
         "Bureau, ordinateur, startup": {"TECH": 3, "ECO": 2},
         "Atelier, usine, chantier": {"ING": 3},
         "Terrain, plein air, exploitation agricole": {"ENV": 3, "SPORT": 1},
         "Contact avec le public (école, agence, hôtel)": {"EDU": 2, "TOUR": 2, "ECO": 1},
         "Studio, atelier de création, médias": {"ARTS": 3},
         "Tribunal, administration, institutions": {"DROIT": 3, "LET": 1},
         "Peu importe": {},
     }},
    {"id": "motivations", "multi": True, "titre": "Qu'est-ce qui compte le plus pour vous ?",
     "options": {
         "Aider les autres": {"SANTE": 2, "EDU": 2},
         "Innover, inventer": {"TECH": 2, "ING": 2, "SCI": 1},
         "Bien gagner sa vie / entreprendre": {"ECO": 2, "TECH": 1},
         "Sécurité de l'emploi": {"EDU": 1, "DROIT": 1, "SANTE": 1},
         "Créer, s'exprimer": {"ARTS": 3},
         "Voyager, travailler à l'international": {"LET": 1, "TOUR": 2, "ECO": 1},
         "Comprendre le monde": {"SCI": 2, "LET": 2},
     }},
]

# matières du dossier liées à chaque domaine (pour le critère « matières fortes »)
DOMAIN_SUBJECTS = {
    "TECH": ["M", "ALGO", "ANG"], "SANTE": ["SVT", "SB", "SP", "M"], "ING": ["M", "SP", "TE"],
    "ECO": ["ECO", "GES", "M"], "ARTS": ["F", "AR", "ANG"], "ENV": ["SVT", "SB", "SP"],
    "EDU": ["AR", "F", "PH"], "LET": ["AR", "F", "ANG", "HG", "PH"], "DROIT": ["AR", "F", "HG", "PH"],
    "SCI": ["M", "SP", "SVT"], "SPORT": ["EPS", "SB"], "TOUR": ["HG", "ANG", "F"],
}

DUREES = ["Peu importe", "Courte (3 ans)", "Longue (5 ans et plus)"]


def interest_scores(answers: dict) -> dict:
    """answers = {id_question: [options choisies]} -> {domaine: 0..100}"""
    pts = {}
    for q in QUESTIONS:
        chosen = answers.get(q["id"], [])
        if isinstance(chosen, str):
            chosen = [chosen]
        for opt in chosen:
            for dom, p in q["options"].get(opt, {}).items():
                pts[dom] = pts.get(dom, 0) + p
    if not pts:
        return {}
    m = max(pts.values())
    return {d: round(100 * p / m, 1) for d, p in pts.items()} if m else {}


# ------------------------------------------------------------------ chances
CHANCES = [
    # (seuil d'écart minimal, clé, libellé, couleur CSS)
    (5, "forte", "Fortes chances", "ok"),
    (0, "bonne", "Bonnes chances (limite)", "good"),
    (-5, "incertaine", "Incertain", "warn"),
    (-15, "difficile", "Difficile", "bad"),
]


def chance(diff: float):
    """Retourne (clé, libellé, couleur) selon l'écart score − dernier orienté."""
    for seuil, key, label, color in CHANCES:
        if diff >= seuil:
            return key, label, color
    return "improbable", "Très improbable", "off"


def bucket(diff: float) -> str:
    """Stratégie pour la liste de vœux : ambitieux / réaliste / sécurité."""
    if diff < 0:
        return "Ambitieux"
    if diff < 8:
        return "Réaliste"
    return "Sécurité"


# ------------------------------------------------------------------ sous-scores
def _score_matieres(f, notes):
    codes = [c for c in DOMAIN_SUBJECTS.get(f["domaine"], []) if c in (notes or {})]
    if not codes:
        return 50.0, False
    return round(100 * sum(notes[c] for c in codes) / (20 * len(codes)), 1), True


def _score_geo(f, prefs):
    villes = prefs.get("villes") or []
    if not villes:
        return 50.0
    if f["ville"] in villes:
        return 100.0
    regions = {VILLE_REGION.get(v) for v in villes}
    return 65.0 if VILLE_REGION.get(f["ville"]) in regions else 30.0


def _score_parcours(f, prefs):
    crit = []
    d = prefs.get("duree", "Peu importe")
    if d != "Peu importe":
        crit.append((d.startswith("Courte") and f["duree"] < 5) or (d.startswith("Longue") and f["duree"] >= 5))
    t = prefs.get("types") or []
    if t:
        crit.append(f["etab_type"] in t)
    if not crit:
        return 50.0
    return round(100 * sum(crit) / len(crit), 1)


def relevance(f, interests, notes, prefs, weights=None):
    w = weights or WEIGHTS
    s_int = interests.get(f["domaine"], 0.0) if interests else 50.0
    s_mat, _ = _score_matieres(f, notes)
    s_geo = _score_geo(f, prefs)
    s_par = _score_parcours(f, prefs)
    total = w["interets"] * s_int + w["matieres"] * s_mat + w["geo"] * s_geo + w["parcours"] * s_par
    return round(total), {"interets": s_int, "matieres": s_mat, "geo": s_geo, "parcours": s_par}


def explain(f, diff, parts, domaines, has_interests, prefs, serie):
    why = []
    if has_interests and parts["interets"] >= 60:
        why.append(f"Correspond à votre intérêt pour « {domaines[f['domaine']]} ».")
    if parts["matieres"] >= 70:
        why.append("Vos notes dans les matières clés de ce domaine sont solides.")
    if parts["geo"] >= 100:
        why.append(f"Située à {f['ville']}, une de vos villes préférées.")
    elif parts["geo"] >= 65 and prefs.get("villes"):
        why.append("Dans la même région qu'une de vos villes préférées.")
    if diff >= 5:
        why.append(f"Votre score dépasse de {diff:.1f} pts le dernier orienté 2026 (marge de sécurité).")
    elif diff >= 0:
        why.append(f"Votre score dépasse de {diff:.1f} pts le dernier orienté 2026 : à la limite, les seuils varient chaque année.")
    else:
        why.append(f"Il vous manque {-diff:.1f} pts par rapport au dernier orienté 2026.")
    warn = []
    if not has_interests:
        warn.append("Questionnaire d'intérêts non rempli : la pertinence est neutre sur ce critère.")
    warn.append("Seuil 2026 indicatif : l'orientation de cette année peut différer. Vérifiez sur le portail officiel.")
    return why, warn


def recommend(user_score, serie, interests=None, notes=None, prefs=None, *, min_diff=-15.0,
              domaine=None, ville=None, limit=None, weights=None):
    """Phase 1 (éligibilité) puis phase 2 (pertinence). Retourne une liste triée de dicts."""
    from .catalog import domaines as _dom
    prefs = prefs or {}
    interests = interests or {}
    dom = _dom()
    out = []
    for f in formations():
        ref = score_ref(f, serie)
        if ref is None:                       # phase 1 : série non orientée dans cette filière
            continue
        diff = round(user_score - ref, 2)
        if diff < min_diff:                   # phase 1 : seuil (marge raisonnable)
            continue
        if domaine and domaine != "Tous" and f["domaine"] != domaine:
            continue
        if ville and ville != "Toutes" and f["ville"] != ville:
            continue
        rel, parts = relevance(f, interests, notes or {}, prefs, weights)
        ckey, clabel, ccolor = chance(diff)
        why, warn = explain(f, diff, parts, dom, bool(interests), prefs, serie)
        out.append({"f": f, "ref": ref, "diff": diff, "chance": ckey, "chance_label": clabel,
                    "chance_color": ccolor, "relevance": rel, "parts": parts, "why": why,
                    "warnings": warn, "bucket": bucket(diff)})
    out.sort(key=lambda r: (-r["relevance"], -r["diff"]))
    return out[:limit] if limit else out


def count_accessible(user_score, serie, margin=0.0) -> int:
    return sum(1 for f in formations() if score_ref(f, serie) is not None
               and user_score >= score_ref(f, serie) - margin)
