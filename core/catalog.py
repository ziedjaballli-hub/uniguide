"""Catalogue des formations (guide d'orientation 2026) : chargement, recherche, filtres."""
import json
import os
import re
import unicodedata
from functools import lru_cache

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

SERIES = [
    "Mathématiques",
    "Sciences Expérimentales",
    "Sciences Techniques",
    "Sciences de l'Informatique",
    "Économie et Gestion",
    "Lettres",
    "Sport",
]
SERIES_AR = {
    "Mathématiques": "رياضيات",
    "Sciences Expérimentales": "علوم تجريبية",
    "Sciences Techniques": "العلوم التقنية",
    "Sciences de l'Informatique": "علوم الإعلامية",
    "Économie et Gestion": "إقتصاد وتصرف",
    "Lettres": "آداب",
    "Sport": "رياضة",
}

# Régions (pour la préférence géographique : même région = proximité)
REGIONS = {
    "Grand Tunis": ["Tunis", "Ariana", "Ben Arous", "Manouba"],
    "Nord-Est": ["Nabeul", "Zaghouan", "Bizerte"],
    "Nord-Ouest": ["Béja", "Jendouba", "Le Kef", "Siliana"],
    "Centre-Est": ["Sousse", "Monastir", "Mahdia"],
    "Centre-Ouest": ["Kairouan", "Kasserine", "Sidi Bouzid"],
    "Sud-Est": ["Sfax", "Gabès", "Médenine", "Tataouine"],
    "Sud-Ouest": ["Gafsa", "Tozeur", "Kébili"],
}
VILLE_REGION = {v: r for r, vs in REGIONS.items() for v in vs}

SCORE_MAX = 200.0


def fold(s: str) -> str:
    """minuscules, sans accents ni tatweel/diacritiques arabes, espaces réduits."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("ـ", "")
    s = re.sub(r"[أإآ]", "ا", s)
    s = s.replace("ى", "ي")
    return re.sub(r"\s+", " ", s.casefold()).strip()


@lru_cache(maxsize=1)
def _load():
    with open(os.path.join(DATA_DIR, "formations.json"), encoding="utf8") as fh:
        raw = json.load(fh)
    for f in raw["formations"]:
        f["_hay"] = fold(" ".join([f["code"], f["filiere"], f["filiere_ar"], f["etab"], f["etab_ar"],
                                    f["ville"], f["univ"], f["domaine"], f["type"]]))
    return raw


def meta():
    r = _load()
    return {"annee": r["annee"], "source": r["source"]}


def domaines() -> dict:
    return dict(_load()["domaines"])


def formations() -> list:
    return _load()["formations"]


def get(code: str):
    for f in formations():
        if f["code"] == code:
            return f
    return None


def villes() -> list:
    return sorted({f["ville"] for f in formations()})


def universites() -> list:
    return sorted({f["univ"] for f in formations()})


def types_etab() -> list:
    return sorted({f["etab_type"] for f in formations()})


def score_ref(f: dict, serie: str):
    """Dernier orienté 2026 pour la série, ou None si la série n'a pas été orientée."""
    return f["scores"].get(serie)


def search(*, ville=None, univ=None, serie=None, domaine=None, texte="", types=None,
           duree=None, type_cursus=None) -> list:
    """Filtre le catalogue. Les paramètres vides (None, '', 'Toutes') sont ignorés."""
    q = fold(texte)
    out = []
    for f in formations():
        if ville and ville != "Toutes" and f["ville"] != ville:
            continue
        if univ and univ != "Toutes" and f["univ"] != univ:
            continue
        if serie and serie != "Toutes" and serie not in f["scores"]:
            continue
        if domaine and domaine != "Tous" and f["domaine"] != domaine:
            continue
        if types and f["etab_type"] not in types:
            continue
        if type_cursus and type_cursus != "Tous" and f["type"] != type_cursus:
            continue
        if duree and duree != "Peu importe":
            long_ = f["duree"] >= 5
            if (duree.startswith("Courte") and long_) or (duree.startswith("Longue") and not long_):
                continue
        if q and not all(tok in f["_hay"] for tok in q.split()):
            continue
        out.append(f)
    return out


def stats() -> dict:
    fs = formations()
    return {
        "formations": len(fs),
        "etablissements": len({(f["etab_ar"], f["ville"]) for f in fs}),
        "villes": len({f["ville"] for f in fs}),
        "universites": len({f["univ"] for f in fs}),
        "scores": sum(len(f["scores"]) for f in fs),
    }
