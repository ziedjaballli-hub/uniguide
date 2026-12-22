"""Moteur de calcul du score d'orientation (FG), paramétrable et versionné (RG04, RG05).

Structure du score tunisien : FG = 4·MG + (matières fondamentales, coefficients cumulés = 4) + 1·F + 1·Ang
-> total des coefficients = 10, score maximum = 200 (+ éventuellement une matière spécifique FS
pour certaines filières : T = FG + FS).

Les coefficients par série sont dans data/formules.json : ils sont modifiables sans toucher au code et
doivent être validés avec le guide officiel de l'année (l'interface affiche « estimation pédagogique »).
"""
import json
import os

from .catalog import DATA_DIR

SUBJECTS = {
    "MG": "Moyenne générale du bac",
    "M": "Mathématiques",
    "SP": "Sciences physiques",
    "SVT": "Sciences de la vie et de la terre",
    "TE": "Technologie",
    "ALGO": "Algorithmique & programmation",
    "ECO": "Économie",
    "GES": "Gestion",
    "HG": "Histoire-Géographie",
    "AR": "Arabe",
    "PH": "Philosophie",
    "SB": "Sciences biologiques",
    "EPS": "Sport (épreuve)",
    "F": "Français",
    "ANG": "Anglais",
}

RULES_PATH = os.path.join(DATA_DIR, "formules.json")

DEFAULT_RULES = {
    "version": "2026.1",
    "statut": "estimation pédagogique",
    "note": "Coefficients à valider avec le guide d'orientation officiel de l'année.",
    "series": {
        "Mathématiques":              {"MG": 4, "M": 2,   "SP": 1.5, "SVT": 0.5, "F": 1, "ANG": 1},
        "Sciences Expérimentales":    {"MG": 4, "M": 1,   "SP": 1.5, "SVT": 1.5, "F": 1, "ANG": 1},
        "Sciences Techniques":        {"MG": 4, "M": 1.5, "SP": 1,   "TE": 1.5,  "F": 1, "ANG": 1},
        "Sciences de l'Informatique": {"MG": 4, "M": 1.5, "ALGO": 1.5, "SP": 1,   "F": 1, "ANG": 1},
        "Économie et Gestion":        {"MG": 4, "ECO": 1.5, "GES": 1.5, "M": 0.5, "HG": 0.5, "F": 1, "ANG": 1},
        "Lettres":                    {"MG": 4, "AR": 1.5, "PH": 1.5, "HG": 1, "F": 1, "ANG": 1},
        "Sport":                      {"MG": 4, "SB": 1.5, "SP": 1, "M": 0.5, "EPS": 1, "F": 1, "ANG": 1},
    },
}


def load_rules() -> dict:
    try:
        with open(RULES_PATH, encoding="utf8") as fh:
            rules = json.load(fh)
        validate_rules(rules)
        return rules
    except (OSError, ValueError, KeyError):
        return json.loads(json.dumps(DEFAULT_RULES))


def validate_rules(rules: dict) -> None:
    """Lève ValueError si la configuration est invalide."""
    if not isinstance(rules, dict) or "series" not in rules or "version" not in rules:
        raise ValueError("Il faut les clés 'version' et 'series'.")
    for serie, coefs in rules["series"].items():
        if "MG" not in coefs:
            raise ValueError(f"{serie} : le coefficient MG est obligatoire.")
        for code, c in coefs.items():
            if code not in SUBJECTS:
                raise ValueError(f"{serie} : matière inconnue « {code} ».")
            if not isinstance(c, (int, float)) or c <= 0 or c > 10:
                raise ValueError(f"{serie} : coefficient invalide pour {code}.")
        total = sum(coefs.values())
        if abs(total - 10) > 1e-9:
            raise ValueError(f"{serie} : la somme des coefficients vaut {total} (attendu 10).")


def save_rules(rules: dict) -> None:
    validate_rules(rules)
    with open(RULES_PATH, "w", encoding="utf8") as fh:
        json.dump(rules, fh, ensure_ascii=False, indent=2)


def subjects_for(serie: str, rules: dict = None) -> list:
    """Codes matières à saisir pour la série (MG en premier)."""
    rules = rules or load_rules()
    coefs = rules["series"][serie]
    return list(coefs.keys())


def check_notes(serie: str, notes: dict, rules: dict = None) -> list:
    """Erreurs bloquantes (RG02) : notes hors échelle ou matières manquantes. Rien n'est corrigé en silence."""
    rules = rules or load_rules()
    errors = []
    for code in rules["series"][serie]:
        v = notes.get(code)
        if v is None:
            errors.append(f"{SUBJECTS[code]} : note manquante.")
        elif not isinstance(v, (int, float)) or v < 0 or v > 20:
            errors.append(f"{SUBJECTS[code]} : la note doit être comprise entre 0 et 20.")
    return errors


def compute(serie: str, notes: dict, fs: float = 0.0, rules: dict = None) -> dict:
    """Calcule le score FG (+FS). Retourne le détail des contributions (RG05)."""
    rules = rules or load_rules()
    if serie not in rules["series"]:
        raise ValueError(f"Série inconnue : {serie}")
    errs = check_notes(serie, notes, rules)
    if errs:
        raise ValueError(" ; ".join(errs))
    if fs < 0 or fs > 40:
        raise ValueError("Les points de matière spécifique doivent être compris entre 0 et 40.")
    detail, total = [], 0.0
    for code, coef in rules["series"][serie].items():
        n = float(notes[code])
        detail.append({"code": code, "matiere": SUBJECTS[code], "note": n, "coef": coef,
                       "points": round(n * coef, 4)})
        total += n * coef
    return {
        "score": round(total + fs, 2),
        "fg": round(total, 2),
        "fs": round(fs, 2),
        "max": 200.0 + fs,
        "detail": detail,
        "version": rules["version"],
        "statut": rules.get("statut", ""),
        "serie": serie,
        "mg": float(notes["MG"]),
    }
