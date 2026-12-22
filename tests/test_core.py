import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["UNIGUIDE_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
import pytest
from core import catalog, scoring, recommender, db

def test_catalog_complet():
    s = catalog.stats()
    assert s["formations"] == 722 and s["scores"] == 2830 and s["villes"] == 24
    assert set(catalog.SERIES) >= {k for f in catalog.formations() for k in f["scores"]}
    f = catalog.get("10101")
    assert f["ville"] == "Tunis" and f["scores"]["Lettres"] == 100.4409

def test_recherche():
    assert all(f["ville"] == "Sfax" for f in catalog.search(ville="Sfax"))
    assert catalog.search(texte="médecine dentaire")
    assert catalog.search(texte="الطب")
    assert catalog.search(texte="10101")[0]["code"] == "10101"
    assert all("Mathématiques" in f["scores"] for f in catalog.search(serie="Mathématiques"))

def test_rules_valides():
    scoring.validate_rules(scoring.load_rules())
    bad = scoring.load_rules(); bad["series"]["Lettres"]["MG"] = 3
    with pytest.raises(ValueError): scoring.validate_rules(bad)

def test_score_max_200():
    notes = {c: 20 for c in scoring.subjects_for("Mathématiques")}
    r = scoring.compute("Mathématiques", notes)
    assert r["score"] == 200.0 and r["version"]
    assert sum(d["coef"] for d in r["detail"]) == 10

def test_notes_invalides_non_corrigees():
    notes = {c: 12 for c in scoring.subjects_for("Lettres")}
    notes["PH"] = 25
    with pytest.raises(ValueError): scoring.compute("Lettres", notes)
    del notes["PH"]
    with pytest.raises(ValueError): scoring.compute("Lettres", notes)

def test_chances():
    assert recommender.chance(6)[0] == "forte" and recommender.chance(0)[0] == "bonne"
    assert recommender.chance(-3)[0] == "incertaine" and recommender.chance(-10)[0] == "difficile"
    assert recommender.chance(-30)[0] == "improbable"

def test_reco_filtre_et_tri():
    notes = {"MG": 15, "M": 16, "SP": 15, "SVT": 14, "F": 13, "ANG": 14}
    inter = recommender.interest_scores({"activites": ["Programmer, créer des applications"]})
    recs = recommender.recommend(150, "Mathématiques", inter, notes, {"villes": ["Tunis"]})
    assert recs and all(r["diff"] >= -15 for r in recs)
    assert all("Mathématiques" in r["f"]["scores"] for r in recs)
    rel = [r["relevance"] for r in recs]; assert rel == sorted(rel, reverse=True)
    # un fort intérêt ne rend pas éligible une formation hors seuil (RG08)
    assert not any(r["diff"] < -15 for r in recs)
    assert recs[0]["why"] and recs[0]["warnings"]

def test_comptes_et_securite():
    db.init()
    rec = db.register("a@b.tn", "motdepasse1", "Amel")
    u = db.login("a@b.tn", "motdepasse1")
    assert u["role"] == "eleve"
    with pytest.raises(ValueError): db.register("a@b.tn", "motdepasse1")
    with pytest.raises(ValueError): db.register("x", "motdepasse1")
    with pytest.raises(ValueError): db.register("c@d.tn", "court")
    for _ in range(5):
        with pytest.raises(ValueError): db.login("a@b.tn", "faux")
    with pytest.raises(ValueError, match="Trop"): db.login("a@b.tn", "motdepasse1")
    with db.conn() as c: c.execute("DELETE FROM attempts")
    new = db.reset_password("a@b.tn", rec, "nouveaumdp1")
    assert new != rec
    assert db.login("a@b.tn", "nouveaumdp1")["email"] == "a@b.tn"
    with pytest.raises(ValueError): db.login("a@b.tn", "motdepasse1")

def test_dossier_voeux_messages():
    db.init()
    db.register("z@z.tn", "motdepasse1")
    with db.conn() as c: c.execute("DELETE FROM attempts")
    u = db.login("z@z.tn", "motdepasse1")["id"]
    db.save_dossier(u, "Lettres", 2026, "calcul", {"MG": 12}, 0, 100.5, 12, "2026.1")
    d = db.get_dossier(u); assert d["score"] == 100.5 and d["notes"]["MG"] == 12
    for c in ("10101", "10102", "10103"): db.voeu_add(u, c)
    db.voeu_move(u, "10103", -1)
    assert [v["code"] for v in db.voeux_list(u)] == ["10101", "10103", "10102"]
    db.voeu_remove(u, "10101")
    assert [v["rang"] for v in db.voeux_list(u)] == [1, 2]
    db.message_send(u, "Aide", "Bonjour")
    mid = db.messages_of(u)[0]["id"]; db.message_reply(mid, "OK")
    assert db.messages_of(u)[0]["reponse"] == "OK"
    db.delete_account(u); assert db.get_dossier(u) is None and not db.voeux_list(u)
