"""UniGuide — application d'orientation universitaire (Tunisie, guide 2026).
Lancer :  streamlit run app.py
"""
import csv
import io
import json
import time

import streamlit as st

import ui
from core import catalog, db, recommender, scoring

db.init()
st.set_page_config(page_title="UniGuide — Cap sur ton orientation", page_icon="🧭", layout="wide",
                   initial_sidebar_state="auto")
st.markdown(f"<style>{ui.CSS}</style>", unsafe_allow_html=True)

S = st.session_state
for k, v in {"user": None, "compare": [], "detail": None, "new_recovery": None}.items():
    S.setdefault(k, v)

DOM = catalog.domaines()
DOM_BY_LABEL = {v: k for k, v in DOM.items()}
PAGE_SIZE = 12


# ============================================================ utilitaires
def go(page):
    S["_goto"] = page
    st.rerun()


def label_of(code):
    f = catalog.get(code)
    return f"[{f['code']}] {f['filiere']} — {f['etab']} ({f['ville']})" if f else code


def fmt_date(ts):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(ts)) if ts else ""


def load_ctx():
    u = S["user"]
    if not u:
        return None
    rep, prefs = db.get_interets(u["id"])
    return {"dossier": db.get_dossier(u["id"]), "reponses": rep, "prefs": prefs,
            "interests": recommender.interest_scores(rep), "voeux": db.voeux_list(u["id"])}


def me(ctx):
    """(série, score, notes) du dossier, ou (None, None, {})."""
    d = ctx and ctx["dossier"]
    return (d["serie"], d["score"], d["notes"]) if d else (None, None, {})


def need_dossier(ctx) -> bool:
    if ctx and ctx["dossier"]:
        return True
    st.markdown(ui.alert("Renseignez d'abord votre dossier (série + notes ou score officiel) pour voir vos chances.", "info"),
                unsafe_allow_html=True)
    if S["user"] and st.button("📚 Compléter mon dossier", type="primary"):
        go("📚 Mon dossier")
    return False


def action_buttons(f, key, ctx, show_detail=True):
    code = f["code"]
    cols = st.columns([1, 1, 1, 3])
    if show_detail and cols[0].button("🔎 Détails", key=f"{key}_d_{code}"):
        S["detail"] = code
        st.rerun()
    if not S["user"]:
        cols[1].caption("Connectez-vous pour enregistrer des vœux")
    elif code in {v["code"] for v in ctx["voeux"]}:
        cols[1].button("✅ Dans mes vœux", key=f"{key}_v_{code}", disabled=True)
    elif cols[1].button("⭐ Aux vœux", key=f"{key}_v_{code}"):
        db.voeu_add(S["user"]["id"], code)
        S["flash"] = "Formation ajoutée à vos vœux."
        st.rerun()
    if code in S["compare"]:
        cols[2].button("⚖️ Dans le comparateur", key=f"{key}_c_{code}", disabled=True)
    elif cols[2].button("⚖️ Comparer", key=f"{key}_c_{code}"):
        if len(S["compare"]) >= 4:
            S["flash"] = "Le comparateur est limité à 4 formations."
        else:
            S["compare"].append(code)
            S["flash"] = "Formation ajoutée au comparateur."
        st.rerun()


def detail_panel(ctx):
    code = S.get("detail")
    f = catalog.get(code) if code else None
    if not f:
        return
    serie, score, _ = me(ctx)
    st.markdown(f"### 🔎 Détail de la formation")
    st.markdown(ui.card(f, serie, score), unsafe_allow_html=True)
    st.markdown(ui.series_bars(f, serie, score), unsafe_allow_html=True)
    ref = catalog.score_ref(f, serie) if serie else None
    if ref is not None and score is not None:
        diff = score - ref
        _, lab, _ = recommender.chance(diff)
        if diff >= 0:
            msg = (f"Avec {score:.2f} pts, vous êtes {diff:.2f} pts au-dessus du dernier orienté 2026 ({ref:.2f}) — {lab}. "
                   f"Stratégie conseillée : « {recommender.bucket(diff)} ».")
        else:
            msg = (f"Il vous manque {-diff:.2f} pts (≈ {-diff / 4:.2f} point de moyenne générale, coefficient 4) pour atteindre "
                   f"le dernier orienté 2026 ({ref:.2f}). Stratégie : « Ambitieux ».")
        st.markdown(ui.alert(msg, "info"), unsafe_allow_html=True)
    elif serie:
        st.markdown(ui.alert(f"La série « {serie} » n'a pas été orientée dans cette filière en 2026 (elle n'apparaît pas dans le guide).", ""),
                    unsafe_allow_html=True)
    st.caption("Certaines filières ajoutent des points de matière spécifique (T = FG + FS) : le score du guide est le total T. "
               "Seuils 2026 indicatifs, à vérifier sur le portail officiel.")
    c1, _ = st.columns([1, 5])
    if c1.button("✖ Fermer", key="close_detail"):
        S["detail"] = None
        st.rerun()
    action_buttons(f, "dp", ctx, show_detail=False)
    st.markdown("---")


# ============================================================ authentification
def page_auth():
    st.markdown(f'<div class="ug-hero"><div class="grow"><h1>Trouvez votre cap 🧭</h1>'
                f'<p>Calculez votre score, explorez les {catalog.stats()["formations"]} formations du guide 2026 '
                f'et construisez une liste de vœux réaliste.</p></div></div>', unsafe_allow_html=True)
    st.write("")
    _, auth_col, _ = st.columns([1, 2, 1])
    with auth_col:
        st.markdown('<div class="ug-auth-marker"></div>', unsafe_allow_html=True)
        if S["new_recovery"]:
            code, user = S["new_recovery"]
            st.success("Compte créé ! Voici votre **code de récupération** : il permet de réinitialiser votre mot de passe. "
                       "Notez-le maintenant, il ne sera plus affiché.")
            st.code(code)
            if st.button("J'ai noté mon code → continuer", type="primary"):
                S["user"], S["new_recovery"] = user, None
                go("🏠 Accueil")
            return
        t1, t2, t3 = st.tabs(["Se connecter", "Créer un compte", "Mot de passe oublié"])
        with t1, st.form("f_login"):
            email = st.text_input("Email")
            pw = st.text_input("Mot de passe", type="password")
            if st.form_submit_button("Se connecter", type="primary"):
                try:
                    S["user"] = db.login(email, pw)
                    go("🏠 Accueil")
                except ValueError as e:
                    st.error(str(e))
        with t2, st.form("f_register"):
            nom = st.text_input("Prénom (facultatif)")
            email = st.text_input("Email", key="reg_email")
            pw = st.text_input("Mot de passe (8 caractères minimum)", type="password", key="reg_pw")
            ok = st.checkbox("J'accepte que mes notes et préférences soient enregistrées pour calculer mes recommandations. "
                             "Je peux exporter ou supprimer mes données à tout moment (menu « Mon compte »).")
            if st.form_submit_button("Créer mon compte", type="primary"):
                if not ok:
                    st.error("Le consentement est nécessaire pour créer un compte.")
                else:
                    try:
                        rec = db.register(email, pw, nom)
                        S["new_recovery"] = (rec, db.login(email, pw))
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
        with t3, st.form("f_reset"):
            email = st.text_input("Email du compte", key="rs_email")
            rec = st.text_input("Code de récupération (XXXX-XXXX-XXXX-XXXX)")
            pw = st.text_input("Nouveau mot de passe", type="password", key="rs_pw")
            if st.form_submit_button("Réinitialiser"):
                try:
                    new = db.reset_password(email, rec, pw)
                    st.success("Mot de passe modifié. Votre NOUVEAU code de récupération (à noter) :")
                    st.code(new)
                except ValueError as e:
                    st.error(str(e))


# ============================================================ accueil
def page_home(ctx):
    u = S["user"]
    nom = u["nom"] or u["email"].split("@")[0]
    serie, score, notes = me(ctx)
    d = ctx["dossier"]
    gauge = ui.gauge(score) if score is not None else ""
    sub = (f"Série {serie} · MG {d['mg']:.2f} · {'score officiel saisi' if d['mode'] == 'officiel' else 'score calculé (' + d['version'] + ')'}"
           if d else "Commencez par renseigner votre dossier pour découvrir vos chances.")
    st.markdown(f'<div class="ug-hero"><div class="grow"><h1>Bonjour {ui.h(nom)} 👋</h1><p>{ui.h(sub)}</p></div>{gauge}</div>',
                unsafe_allow_html=True)
    if d:
        acc = recommender.count_accessible(score, serie)
        near = recommender.count_accessible(score, serie, margin=5) - acc
        total = sum(1 for f in catalog.formations() if serie in f["scores"])
        top = max(ctx["interests"].items(), key=lambda t: t[1])[0] if ctx["interests"] else None
        st.markdown(ui.kpis([(acc, "formations où vous auriez été orienté en 2026"), (near, "à portée (moins de 5 pts)"),
                             (total, "filières du guide ouvertes à votre série"),
                             (DOM[top].split(" &")[0] if top else "—", "domaine n°1 de votre profil")]), unsafe_allow_html=True)
    left, right = st.columns([3, 2])
    with right:
        st.markdown("#### Votre parcours")
        st.markdown(ui.steps([("Dossier scolaire et score", bool(d)), ("Questionnaire d'intérêts", bool(ctx["interests"])),
                              ("Au moins 5 vœux", len(ctx["voeux"]) >= 5), ("Comparer des formations", bool(S["compare"]))]),
                    unsafe_allow_html=True)
        st.markdown("#### Notifications")
        notes_ = []
        if not d:
            notes_.append("Dossier incomplet : sans score, aucune recommandation fiable.")
        if not ctx["interests"]:
            notes_.append("Questionnaire d'intérêts non rempli : vos recommandations restent neutres sur ce critère.")
        if d and len(ctx["voeux"]) < 5:
            notes_.append("Votre liste de vœux est courte : visez un équilibre ambitieux / réaliste / sécurité.")
        if d and d["mode"] == "calcul":
            notes_.append(f"Score calculé avec les coefficients « {d['version']} » (estimation pédagogique) : comparez-le à votre score officiel.")
        for m in db.messages_of(u["id"]):
            if m["reponse"] and m["repondu"]:
                notes_.append(f"Le conseiller a répondu à « {m['sujet']} ».")
                break
        for n in notes_ or ["Tout est à jour ✅"]:
            st.markdown(ui.alert(n, "info"), unsafe_allow_html=True)
    with left:
        st.markdown("#### Vos meilleures pistes")
        if d:
            recs = recommender.recommend(score, serie, ctx["interests"], notes, ctx["prefs"], limit=3)
            if not recs:
                st.info("Aucune formation du guide dans votre fourchette de score. Explorez le catalogue complet.")
            for r in recs:
                st.markdown(ui.card(r["f"], serie, score, extra_html=f'<div class="row" style="margin-top:.6rem"><span class="meta">Pertinence</span>{ui.relevance_meter(r["relevance"])}</div>'),
                            unsafe_allow_html=True)
            if st.button("🎯 Voir toutes mes recommandations", type="primary"):
                go("🎯 Pour moi")
        else:
            if st.button("📚 Renseigner mon dossier", type="primary"):
                go("📚 Mon dossier")


# ============================================================ dossier
def page_dossier(ctx):
    u, d = S["user"], ctx["dossier"]
    rules = scoring.load_rules()
    st.header("📚 Mon dossier scolaire")
    c1, c2, c3 = st.columns([2, 1, 2])
    serie = c1.selectbox("Série du bac", catalog.SERIES, index=catalog.SERIES.index(d["serie"]) if d else 1)
    annee = int(c2.number_input("Année du bac", 2020, 2035, value=int(d["annee"]) if d and d["annee"] else 2026, step=1))
    mode = c3.radio("Source du score", ["Calculer depuis mes notes", "J'ai déjà mon score officiel"], horizontal=True,
                    index=1 if d and d["mode"] == "officiel" else 0)

    if mode.startswith("J'ai"):
        a, b = st.columns(2)
        mg = a.number_input("Moyenne générale (MG)", 0.0, 20.0, value=float(d["mg"]) if d else 12.0, step=0.01, format="%.2f")
        sc = b.number_input("Score officiel (T)", 0.0, 260.0, value=float(d["score"]) if d else 100.0, step=0.01, format="%.2f")
        if mg < 10:
            st.warning("Le baccalauréat exige une moyenne générale d'au moins 10.")
        st.markdown(ui.alert("Score importé depuis une source officielle : il est utilisé tel quel pour les chances.", "info"), unsafe_allow_html=True)
        if st.button("💾 Enregistrer mon dossier", type="primary"):
            db.save_dossier(u["id"], serie, annee, "officiel", {"MG": mg}, 0.0, round(sc, 2), mg, "officiel")
            S["flash"] = "Dossier enregistré."
            st.rerun()
    else:
        st.markdown(ui.alert(f"Coefficients « {rules['version']} » — {rules.get('statut', '')}. {rules.get('note', '')}", "info"), unsafe_allow_html=True)
        codes = scoring.subjects_for(serie, rules)
        saved = d["notes"] if d and d["serie"] == serie and d["mode"] == "calcul" else {}
        cols = st.columns(3)
        notes = {}
        for i, code in enumerate(codes):
            coef = rules["series"][serie][code]
            notes[code] = cols[i % 3].number_input(f"{scoring.SUBJECTS[code]} (coef. {coef:g})", 0.0, 20.0,
                                                   value=float(saved.get(code, 12.0)), step=0.01, format="%.2f",
                                                   key=f"n_{serie}_{code}")
        with st.expander("Ma filière ajoute une matière spécifique (FS) ?"):
            fs = st.number_input("Points de matière spécifique (FS)", 0.0, 40.0, value=float(d["fs"]) if d and d["fs"] else 0.0,
                                 step=0.01, format="%.2f", help="Certaines filières (arts, sport, architecture…) ajoutent un test spécifique : T = FG + FS.")
        if notes["MG"] < 10:
            st.warning("Le baccalauréat exige une moyenne générale d'au moins 10.")
        try:
            res = scoring.compute(serie, notes, fs, rules)
        except ValueError as e:
            st.error(str(e))
            return
        left, right = st.columns([2, 3])
        with left:
            st.markdown(f'<div class="ug-hero" style="justify-content:center">{ui.gauge(res["score"], res["max"])}</div>', unsafe_allow_html=True)
            st.caption(f"Formule {res['version']} · {res['statut']}")
        with right:
            st.markdown(ui.detail_table(res["detail"]), unsafe_allow_html=True)
        if st.button("💾 Enregistrer mon dossier", type="primary"):
            db.save_dossier(u["id"], serie, annee, "calcul", notes, fs, res["score"], res["mg"], res["version"])
            S["flash"] = f"Dossier enregistré — score {res['score']:.2f}."
            st.rerun()
    hist = db.get_historique(u["id"], 10)
    if hist:
        st.markdown("#### Historique de mon dossier")
        st.dataframe([{"Date": fmt_date(x["created"]), "Série": x["serie"], "Score": x["score"], "MG": x["mg"],
                       "Source": "officiel" if x["mode"] == "officiel" else "calculé", "Formule": x["version"]} for x in hist],
                     use_container_width=True, hide_index=True)


# ============================================================ intérêts
def page_interets(ctx):
    u = S["user"]
    st.header("💡 Mes intérêts et préférences")
    st.caption("Vos réponses influencent le classement des recommandations, jamais votre éligibilité.")
    rep, prefs = ctx["reponses"], ctx["prefs"]
    with st.form("f_interets"):
        answers = {}
        for q in recommender.QUESTIONS:
            opts = list(q["options"])
            if q["multi"]:
                answers[q["id"]] = st.multiselect(q["titre"], opts, default=[o for o in rep.get(q["id"], []) if o in opts])
            else:
                cur = rep.get(q["id"], [])
                cur = cur[0] if isinstance(cur, list) and cur else (cur if isinstance(cur, str) else opts[-1])
                answers[q["id"]] = [st.selectbox(q["titre"], opts, index=opts.index(cur) if cur in opts else len(opts) - 1)]
        st.markdown("##### Préférences")
        a, b, c = st.columns(3)
        villes = a.multiselect("Villes préférées", catalog.villes(), default=[v for v in prefs.get("villes", []) if v in catalog.villes()])
        duree = b.selectbox("Durée d'études", recommender.DUREES,
                            index=recommender.DUREES.index(prefs.get("duree", "Peu importe")) if prefs.get("duree", "Peu importe") in recommender.DUREES else 0)
        types = c.multiselect("Types d'établissement", catalog.types_etab(), default=[t for t in prefs.get("types", []) if t in catalog.types_etab()])
        if st.form_submit_button("💾 Enregistrer", type="primary"):
            db.save_interets(u["id"], answers, {"villes": villes, "duree": duree, "types": types})
            S["flash"] = "Préférences enregistrées."
            st.rerun()
    if ctx["interests"]:
        st.markdown("#### Votre profil d'intérêts")
        st.markdown(ui.domain_bars(ctx["interests"]), unsafe_allow_html=True)


# ============================================================ explorer
def page_explorer(ctx):
    st.header("🏛️ Explorer les formations")
    detail_panel(ctx)
    serie, score, notes = me(ctx)
    st.caption(f"{catalog.stats()['formations']} formations · {catalog.stats()['etablissements']} établissements · "
               f"{catalog.stats()['villes']} villes — {catalog.meta()['source']}")
    st.markdown(ui.alert("Le guide ne liste que les filières qui ont atteint leur capacité d'accueil en 2026. "
                         "Une filière absente n'est pas supprimée : elle n'était simplement pas saturée (souvent plus accessible) — "
                         "consultez le guide officiel complet.", "info"), unsafe_allow_html=True)
    with st.container():
        st.markdown('<div class="ug-filter-marker"></div>', unsafe_allow_html=True)
        a, b, c, d_ = st.columns(4)
        ville = a.selectbox("Ville", ["Toutes"] + catalog.villes())
        univ = b.selectbox("Université", ["Toutes"] + catalog.universites())
        dom_l = c.selectbox("Domaine", ["Tous"] + list(DOM.values()))
        cursus = d_.selectbox("Cursus", ["Tous", "Licence", "Cycle préparatoire", "Médecine", "Médecine dentaire", "Pharmacie", "Architecture", "Bachelor"])
        e, f_, g = st.columns([3, 2, 2])
        texte = e.text_input("🔍 Recherche (nom FR/AR, établissement, code…)")
        only_me = f_.checkbox("Seulement ma série", value=bool(serie), disabled=not serie)
        sorts = ["Plus accessibles d'abord", "Plus sélectives d'abord", "Pertinence pour moi", "Ville", "Code"] if serie else ["Ville", "Code", "Plus sélectives d'abord"]
        sort = g.selectbox("Trier par", sorts)

    res = catalog.search(ville=ville, univ=univ, domaine=DOM_BY_LABEL.get(dom_l, "Tous"), texte=texte, type_cursus=cursus,
                         serie=serie if (serie and only_me) else None)
    rel = {}
    if serie:
        for f in res:
            rel[f["code"]] = recommender.relevance(f, ctx["interests"], notes, ctx["prefs"])[0]
    key_ref = lambda f: (catalog.score_ref(f, serie) if serie else None) if serie else min(f["scores"].values())
    if sort == "Plus accessibles d'abord":
        res.sort(key=lambda f: (key_ref(f) is None, key_ref(f) or 0))
    elif sort == "Plus sélectives d'abord":
        res.sort(key=lambda f: -(key_ref(f) or 0))
    elif sort == "Pertinence pour moi":
        res.sort(key=lambda f: -rel.get(f["code"], 0))
    elif sort == "Ville":
        res.sort(key=lambda f: (f["ville"], f["filiere"]))
    else:
        res.sort(key=lambda f: f["code"])

    pages = max(1, -(-len(res) // PAGE_SIZE))
    st.markdown(f"**{len(res)} formation(s)**")
    if pages > 1:
        with st.container():
            st.markdown('<div class="ug-pagination-marker"></div>', unsafe_allow_html=True)
            pg = int(st.number_input("Page", 1, pages, 1, step=1))
    else:
        pg = 1
    if not res:
        st.warning("Aucune formation ne correspond à ces critères.")
    for f in res[(pg - 1) * PAGE_SIZE: pg * PAGE_SIZE]:
        extra = ""
        if serie and f["code"] in rel:
            extra = f'<div class="row" style="margin-top:.6rem"><span class="meta">Pertinence</span>{ui.relevance_meter(rel[f["code"]])}</div>'
        st.markdown(ui.card(f, serie, score, extra_html=extra), unsafe_allow_html=True)
        action_buttons(f, "ex", ctx)


# ============================================================ recommandations
def page_reco(ctx):
    st.header("🎯 Recommandations pour moi")
    detail_panel(ctx)
    if not need_dossier(ctx):
        return
    serie, score, notes = me(ctx)
    if not ctx["interests"]:
        st.markdown(ui.alert("Questionnaire d'intérêts non rempli : le critère « intérêts » reste neutre (50/100).", ""), unsafe_allow_html=True)
        if st.button("💡 Remplir le questionnaire"):
            go("💡 Mes intérêts")
    a, b, c = st.columns(3)
    dom_l = a.selectbox("Domaine", ["Tous"] + list(DOM.values()))
    ville = b.selectbox("Ville", ["Toutes"] + catalog.villes())
    marge = c.slider("Afficher jusqu'à … pts au-dessus de mon score", 0, 40, 15,
                     help="Les formations plus sélectives que votre score + cette marge sont masquées (phase 1 : filtres obligatoires).")
    recs = recommender.recommend(score, serie, ctx["interests"], notes, ctx["prefs"], min_diff=-float(marge),
                                 domaine=DOM_BY_LABEL.get(dom_l, "Tous"), ville=ville)
    st.caption(f"{len(recs)} formation(s) compatibles avec votre série ({serie}) et votre score ({score:.2f}). "
               "Pertinence = 45 % intérêts + 25 % matières fortes + 20 % lieu + 10 % parcours.")
    t1, t2 = st.tabs(["🎯 Classement par pertinence", "🧭 Plan de vœux équilibré"])
    with t1:
        n = st.selectbox("Nombre à afficher", [10, 20, 50], index=0)
        if not recs:
            st.info("Aucune formation dans cette fourchette : augmentez la marge ou changez de filtre.")
        for r in recs[:n]:
            extra = (f'<div class="row" style="margin-top:.6rem"><span class="meta">Pertinence</span>'
                     f'{ui.relevance_meter(r["relevance"])}{ui.chip(r["bucket"], "dom")}</div>')
            st.markdown(ui.card(r["f"], serie, score, extra_html=extra), unsafe_allow_html=True)
            with st.expander("Pourquoi cette recommandation ?"):
                for w in r["why"]:
                    st.markdown(f"- {w}")
                p = r["parts"]
                st.caption(f"Intérêts {p['interets']:.0f} · Matières {p['matieres']:.0f} · Lieu {p['geo']:.0f} · Parcours {p['parcours']:.0f}")
                for w in r["warnings"]:
                    st.caption("⚠️ " + w)
            action_buttons(r["f"], "rc", ctx)
    with t2:
        st.markdown("Un bon dossier de vœux mélange des choix **ambitieux** (score sous le dernier orienté), **réalistes** "
                    "(0 à 8 pts de marge) et **de sécurité** (marge confortable).")
        groups = {"Ambitieux": [], "Réaliste": [], "Sécurité": []}
        for r in recs:
            groups[r["bucket"]].append(r)
        for name, items in groups.items():
            st.markdown(f"#### {name} — {len(items)} option(s)")
            for r in items[:3]:
                st.markdown(ui.card(r["f"], serie, score), unsafe_allow_html=True)
                action_buttons(r["f"], f"pl{name[:2]}", ctx)
        if st.button("✨ Créer ma liste : 3 ambitieux + 4 réalistes + 3 sécurité", type="primary"):
            added = 0
            for name, k in (("Ambitieux", 3), ("Réaliste", 4), ("Sécurité", 3)):
                for r in groups[name][:k]:
                    db.voeu_add(S["user"]["id"], r["f"]["code"])
                    added += 1
            S["flash"] = f"{added} formations ajoutées à vos vœux (les doublons sont ignorés)."
            go("⭐ Mes vœux")


# ============================================================ comparateur
def page_compare(ctx):
    st.header("⚖️ Comparer des formations")
    detail_panel(ctx)
    codes = [f["code"] for f in catalog.formations()]
    sel = st.multiselect("Choisissez 2 à 4 formations", codes, default=S["compare"], format_func=label_of)
    if len(sel) > 4:
        st.warning("Maximum 4 formations : seules les 4 premières sont comparées.")
        sel = sel[:4]
    S["compare"] = sel
    if st.button("🗑️ Vider le comparateur") and sel:
        S["compare"] = []
        st.rerun()
    if len(sel) < 2:
        st.info("Ajoutez au moins deux formations (depuis « Explorer » avec le bouton ⚖️, ou ci-dessus).")
        return
    serie, score, notes = me(ctx)
    items = [catalog.get(c) for c in sel]
    rel = {f["code"]: recommender.relevance(f, ctx["interests"], notes, ctx["prefs"])[0] for f in items} if ctx else None
    st.markdown(ui.compare_table(items, serie, score, rel), unsafe_allow_html=True)
    if S["user"]:
        st.write("")
        cols = st.columns(len(items))
        have = {v["code"] for v in ctx["voeux"]}
        for col, f in zip(cols, items):
            if f["code"] in have:
                col.button("✅ Dans mes vœux", key=f"cv_{f['code']}", disabled=True)
            elif col.button("⭐ Ajouter aux vœux", key=f"cv_{f['code']}"):
                db.voeu_add(S["user"]["id"], f["code"])
                S["flash"] = "Formation ajoutée à vos vœux."
                st.rerun()


# ============================================================ vœux
def page_voeux(ctx):
    u = S["user"]
    st.header("⭐ Ma liste de vœux")
    detail_panel(ctx)
    items = ctx["voeux"]
    serie, score, _ = me(ctx)
    if not items:
        st.info("Votre liste est vide. Ajoutez des formations depuis « Explorer » ou « Pour moi ».")
        return
    if score is not None:
        buckets = {"Ambitieux": 0, "Réaliste": 0, "Sécurité": 0}
        for v in items:
            f = catalog.get(v["code"])
            ref = catalog.score_ref(f, serie) if f else None
            if ref is not None:
                buckets[recommender.bucket(score - ref)] += 1
        st.markdown(ui.kpis([(buckets["Ambitieux"], "ambitieux"), (buckets["Réaliste"], "réalistes"), (buckets["Sécurité"], "de sécurité")]),
                    unsafe_allow_html=True)
        if buckets["Sécurité"] == 0:
            st.markdown(ui.alert("Aucun vœu de sécurité : ajoutez au moins une formation où vous avez une marge confortable.", ""), unsafe_allow_html=True)
        if buckets["Ambitieux"] == len(items):
            st.markdown(ui.alert("Tous vos vœux sont ambitieux : le risque est élevé.", ""), unsafe_allow_html=True)
    for i, v in enumerate(items, 1):
        f = catalog.get(v["code"])
        if not f:
            continue
        extra = f'<div class="row" style="margin-top:.5rem">{ui.chip(f"Vœu n°{i}", "code")}</div>'
        st.markdown(ui.card(f, serie, score, extra_html=extra), unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns([1, 1, 1, 6])
        if c1.button("⬆", key=f"up_{v['code']}", disabled=i == 1):
            db.voeu_move(u["id"], v["code"], -1)
            st.rerun()
        if c2.button("⬇", key=f"dn_{v['code']}", disabled=i == len(items)):
            db.voeu_move(u["id"], v["code"], 1)
            st.rerun()
        if c3.button("🗑️", key=f"rm_{v['code']}"):
            db.voeu_remove(u["id"], v["code"])
            st.rerun()
        note = c4.text_input("Note personnelle", value=v["note"] or "", key=f"vn_{v['code']}", label_visibility="collapsed",
                             placeholder="Note personnelle (ex. : portes ouvertes le …)", max_chars=300)
        if note != (v["note"] or ""):
            db.voeu_note(u["id"], v["code"], note)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Rang", "Code", "Formation", "Formation (AR)", "Établissement", "Ville", "Dernier orienté 2026 (ma série)", "Note"])
    for i, v in enumerate(items, 1):
        f = catalog.get(v["code"])
        if f:
            w.writerow([i, f["code"], f["filiere"], f["filiere_ar"], f["etab"], f["ville"], catalog.score_ref(f, serie) if serie else "", v["note"]])
    st.download_button("⬇️ Exporter en CSV (Excel)", ("﻿" + buf.getvalue()).encode("utf-8"), "mes_voeux_uniguide.csv", "text/csv")
    st.caption("Rappel : UniGuide prépare votre réflexion. Vous devez saisir vos vœux sur le portail officiel d'orientation.")


# ============================================================ simulateur
def page_sim(ctx):
    st.header("🧪 Simulateur")
    if not need_dossier(ctx):
        return
    serie, score, notes = me(ctx)
    d = ctx["dossier"]
    rules = scoring.load_rules()
    t1, t2 = st.tabs(["Et si mes notes changeaient ?", "🎯 Quel effort pour une formation ?"])
    with t1:
        if serie not in rules["series"]:
            st.info("Série inconnue dans la configuration.")
            return
        codes = scoring.subjects_for(serie, rules)
        base = {c: float(notes.get(c, 12.0)) for c in codes}
        if d["mode"] == "officiel":
            st.markdown(ui.alert("Votre dossier utilise un score officiel : le simulateur part de notes fictives (12/20) pour illustrer.", "info"), unsafe_allow_html=True)
        cols = st.columns(3)
        sim = {c: cols[i % 3].slider(scoring.SUBJECTS[c], 0.0, 20.0, base[c], 0.25, key=f"sim_{serie}_{c}") for i, c in enumerate(codes)}
        res = scoring.compute(serie, sim, float(d["fs"] or 0), rules)
        ref_score = score if d["mode"] == "calcul" else scoring.compute(serie, base, float(d["fs"] or 0), rules)["score"]
        delta = res["score"] - ref_score
        n0, n1 = recommender.count_accessible(ref_score, serie), recommender.count_accessible(res["score"], serie)
        st.markdown(ui.kpis([(f"{res['score']:.2f}", "score simulé"), (f"{delta:+.2f}", "variation"), (n1, f"formations accessibles ({n1 - n0:+d})")]),
                    unsafe_allow_html=True)
        changed = [f for f in catalog.formations() if catalog.score_ref(f, serie) is not None and
                   (min(ref_score, res["score"]) < catalog.score_ref(f, serie) <= max(ref_score, res["score"]))]
        if changed:
            st.markdown(f"#### {'Débloquées' if delta > 0 else 'Perdues'} par ce changement ({len(changed)})")
            for f in sorted(changed, key=lambda f: catalog.score_ref(f, serie))[:8]:
                st.markdown(ui.card(f, serie, res["score"]), unsafe_allow_html=True)
    with t2:
        pool = [f["code"] for f in catalog.formations() if serie in f["scores"]]
        code = st.selectbox("Formation visée", pool, format_func=label_of)
        f = catalog.get(code)
        ref = catalog.score_ref(f, serie)
        gap = ref - score
        st.markdown(ui.card(f, serie, score), unsafe_allow_html=True)
        if gap <= 0:
            st.success(f"Vous dépassez déjà le dernier orienté 2026 de {-gap:.2f} pts.")
        else:
            st.warning(f"Il manque {gap:.2f} pts. Équivalent à +{gap / 4:.2f} point de moyenne générale (coef. 4).")
            rows = []
            for c in codes:
                coef = rules["series"][serie][c]
                need = gap / coef
                cur = float(notes.get(c, 12.0))
                rows.append({"Matière": scoring.SUBJECTS[c], "Coef.": coef, "Note actuelle": cur, "Gain nécessaire (si seule)": round(need, 2),
                             "Faisable ?": "oui" if cur + need <= 20 else "non"})
            st.markdown("Gain de note nécessaire **si cette matière était la seule à progresser** :")
            st.dataframe(rows, use_container_width=True, hide_index=True)


# ============================================================ conseil
def page_conseil(ctx):
    u = S["user"]
    st.header("💬 Parler à un conseiller")
    with st.form("f_msg", clear_on_submit=True):
        sujet = st.text_input("Sujet", max_chars=120)
        corps = st.text_area("Votre question (ne partagez pas de mot de passe)", max_chars=2000)
        if st.form_submit_button("Envoyer", type="primary"):
            try:
                db.message_send(u["id"], sujet, corps)
                S["flash"] = "Message envoyé."
                st.rerun()
            except ValueError as e:
                st.error(str(e))
    for m in db.messages_of(u["id"]):
        with st.expander(f"{m['sujet']} — {fmt_date(m['created'])} {'✅ répondu' if m['reponse'] else '⏳ en attente'}"):
            st.markdown(ui.h(m["corps"]).replace("\n", "<br>"), unsafe_allow_html=True)
            if m["reponse"]:
                st.markdown(ui.alert("Réponse : " + m["reponse"], "info"), unsafe_allow_html=True)


# ============================================================ compte
def page_compte(ctx):
    u = S["user"]
    st.header("⚙️ Mon compte")
    st.write(f"Connecté : **{u['email']}** · rôle : {u['role']}")
    nom = st.text_input("Prénom", value=u["nom"] or "", max_chars=60)
    if st.button("Enregistrer le prénom"):
        db.set_name(u["id"], nom)
        S["user"]["nom"] = nom
        S["flash"] = "Prénom mis à jour."
        st.rerun()
    with st.expander("Changer mon mot de passe"), st.form("f_pw"):
        old = st.text_input("Mot de passe actuel", type="password")
        new = st.text_input("Nouveau mot de passe", type="password")
        if st.form_submit_button("Modifier"):
            try:
                db.change_password(u["id"], old, new)
                st.success("Mot de passe modifié.")
            except ValueError as e:
                st.error(str(e))
    data = {"email": u["email"], "dossier": ctx["dossier"], "historique": db.get_historique(u["id"], 500),
            "interets": ctx["reponses"], "preferences": ctx["prefs"], "voeux": ctx["voeux"], "messages": db.messages_of(u["id"])}
    st.download_button("⬇️ Exporter toutes mes données (JSON)", json.dumps(data, ensure_ascii=False, indent=2, default=str),
                       "mes_donnees_uniguide.json", "application/json")
    with st.expander("🗑️ Supprimer mon compte et mes données"):
        st.warning("Action définitive : dossier, vœux, messages et historique seront effacés.")
        conf = st.text_input("Tapez votre email pour confirmer")
        if st.button("Supprimer définitivement") and conf.strip().lower() == u["email"]:
            db.delete_account(u["id"])
            S["user"] = None
            go("🔑 Connexion")


# ============================================================ administration
def page_admin(ctx):
    u = S["user"]
    if u["role"] not in ("admin", "conseiller"):
        st.error("Accès refusé.")
        return
    st.header("🛠️ Administration")
    is_admin = u["role"] == "admin"
    tabs = st.tabs(["📨 Messages"] + (["📊 Statistiques", "👥 Comptes", "🧮 Formules de score", "🗂️ Catalogue"] if is_admin else []))
    with tabs[0]:
        msgs = db.messages_all()
        if not msgs:
            st.info("Aucun message.")
        for m in msgs:
            with st.expander(f"{'⏳' if not m['repondu'] else '✅'} {m['sujet']} — {m['email']} — {fmt_date(m['created'])}"):
                st.markdown(ui.h(m["corps"]).replace("\n", "<br>"), unsafe_allow_html=True)
                rep = st.text_area("Réponse", value=m["reponse"] or "", key=f"rep_{m['id']}", max_chars=2000)
                if st.button("Envoyer la réponse", key=f"snd_{m['id']}") and rep.strip():
                    db.message_reply(m["id"], rep)
                    st.rerun()
    if not is_admin:
        return
    with tabs[1]:
        s = db.admin_stats()
        st.markdown(ui.kpis([(s["comptes"], "comptes"), (s["dossiers"], "dossiers"), (s["voeux"], "vœux"), (s["messages_ouverts"], "messages ouverts")]), unsafe_allow_html=True)
    with tabs[2]:
        users = db.users_all()
        st.dataframe([{"id": x["id"], "email": x["email"], "rôle": x["role"], "créé": fmt_date(x["created"])} for x in users],
                     use_container_width=True, hide_index=True)
        a, b = st.columns(2)
        uid = a.selectbox("Compte", [x["id"] for x in users], format_func=lambda i: next(x["email"] for x in users if x["id"] == i))
        role = b.selectbox("Nouveau rôle", ["eleve", "conseiller", "admin"])
        if st.button("Appliquer le rôle"):
            db.set_role(uid, role)
            st.success("Rôle mis à jour.")
    with tabs[3]:
        rules = scoring.load_rules()
        st.caption("Chaque série doit avoir MG et des coefficients dont la somme vaut 10. Changez le numéro de version à chaque modification (RG04) : "
                   "les scores déjà enregistrés conservent leur version d'origine (RG05).")
        txt = st.text_area("Configuration (JSON)", json.dumps(rules, ensure_ascii=False, indent=2), height=420)
        if st.button("Valider et enregistrer", type="primary"):
            try:
                new = json.loads(txt)
                scoring.validate_rules(new)
                if new["version"] == rules["version"]:
                    raise ValueError("Changez le numéro de version avant d'enregistrer.")
                scoring.save_rules(new)
                st.success("Formules enregistrées.")
            except (ValueError, json.JSONDecodeError) as e:
                st.error(f"Configuration refusée : {e}")
    with tabs[4]:
        st.json(catalog.stats())
        st.caption("Pour mettre à jour le catalogue : `python tools/parse_sd.py guide.pdf data/formations_raw.json` puis `python tools/build_catalog.py`.")


# ============================================================ navigation
GUEST_PAGES = ["🔑 Connexion", "🏛️ Explorer"]
USER_PAGES = ["🏠 Accueil", "📚 Mon dossier", "💡 Mes intérêts", "🏛️ Explorer", "🎯 Pour moi", "⚖️ Comparer",
              "⭐ Mes vœux", "🧪 Simulateur", "💬 Conseil", "⚙️ Mon compte"]
FUNCS = {"🏠 Accueil": page_home, "📚 Mon dossier": page_dossier, "💡 Mes intérêts": page_interets, "🏛️ Explorer": page_explorer,
         "🎯 Pour moi": page_reco, "⚖️ Comparer": page_compare, "⭐ Mes vœux": page_voeux, "🧪 Simulateur": page_sim,
         "💬 Conseil": page_conseil, "⚙️ Mon compte": page_compte, "🛠️ Administration": page_admin}


def main():
    user = S["user"]
    pages = list(USER_PAGES) if user else list(GUEST_PAGES)
    if user and user["role"] in ("admin", "conseiller"):
        pages.append("🛠️ Administration")
    if "_goto" in S:
        S["page"] = S.pop("_goto")
    if S.get("page") not in pages:
        S["page"] = pages[0]
    with st.sidebar:
        st.markdown(ui.brand(), unsafe_allow_html=True)
        st.caption("GUIDE 2026 · TUNISIE")
        page = st.radio("Navigation", pages, index=pages.index(S["page"]), key="page",
                        label_visibility="collapsed")
    if S.get("flash"):
        st.success(S.pop("flash"))
    ctx = load_ctx()
    if page == "🔑 Connexion":
        page_auth()
    else:
        FUNCS[page](ctx)
    st.markdown(f'<div class="ug-foot">{ui.h(ui.DISCLAIMER)}</div>', unsafe_allow_html=True)


main()
