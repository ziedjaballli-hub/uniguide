"""Composants visuels UniGuide (HTML/CSS purs, sans dépendance Streamlit -> testables et prévisualisables)."""
import html

from core import catalog, recommender

CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root {
  --bg:#0B0F19; --surface:#111827; --surface-raised:#172033; --text:#F8FAFC;
  --muted:#94A3B8; --line:#1E293B; --emerald:#10B981; --emerald-dark:#064E3B;
  --amber:#F59E0B; --gold:#FBBF24; --danger:#F87171;
}
html, body, [class*="css"], .stApp {
  font-family:'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif;
  font-variant-numeric:tabular-nums;
}
.stApp, [data-testid="stAppViewContainer"] { background:var(--bg); color:var(--text); }
#MainMenu, footer { visibility:hidden; }
header[data-testid="stHeader"] { background:transparent; }
.block-container { max-width:1180px; padding-top:1.4rem; }
h1,h2,h3,h4 { color:var(--text); letter-spacing:-.025em; font-weight:700; }
[data-testid="stSidebar"] { background:var(--surface); border-right:1px solid var(--line); }
[data-testid="stSidebar"] > div { background:var(--surface); }
[data-testid="stSidebar"] .stRadio label { color:var(--text); }
[data-testid="stSidebar"] .stRadio [role="radiogroup"] { gap:.25rem; }
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label {
  border:1px solid transparent; border-radius:10px; padding:.45rem .6rem;
  transition:border-color .16s, background .16s, color .16s;
}
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label:hover {
  border-color:var(--amber); background:#F59E0B12;
}
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label:has(input:checked) {
  border-color:#10B98166; background:#10B98118;
}
[data-testid="stTabs"] button { color:var(--muted); }
[data-testid="stTabs"] button:hover { color:var(--amber); }
[data-testid="stTabs"] button[aria-selected="true"] { color:var(--emerald); }
[data-testid="stForm"], [data-testid="stExpander"] {
  border-color:var(--line) !important; background:var(--surface);
}
[data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--line) !important; background:var(--surface); }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
  background:var(--surface); border-color:var(--line);
}
input, textarea { color:var(--text) !important; }
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] { background:var(--emerald); }
[data-testid="stDataFrame"], [data-testid="stTable"] { border:1px solid var(--line); border-radius:12px; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
  border:1px solid var(--line); border-radius:10px; font-weight:600;
  background:var(--surface-raised); color:var(--text); transition:border-color .16s, background .16s;
}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover {
  border-color:var(--emerald); color:var(--text);
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {
  background:var(--emerald); border-color:var(--emerald); color:#04130E;
}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primary"]:hover {
  background:#34D399; border-color:var(--amber);
}
.ar { direction:rtl; unicode-bidi:embed; font-family:'IBM Plex Sans Arabic',sans-serif; }

.ug-brand { display:flex; align-items:center; gap:.6rem; margin:.2rem 0 1rem; color:var(--text); }
.ug-brand b { font-size:1.25rem; letter-spacing:-.03em; }
.ug-brand small { display:block; color:var(--muted); font-size:.72rem; margin-top:-.2rem; }

.ug-hero {
  background:linear-gradient(135deg,#111827 0%,#064E3B 100%); color:var(--text);
  border:1px solid #10B98140; border-radius:22px; padding:1.6rem 1.8rem;
  display:flex; gap:1.5rem; align-items:center; flex-wrap:wrap; position:relative; overflow:hidden;
}
.ug-hero:after {
  content:""; position:absolute; right:-60px; top:-60px; width:220px; height:220px;
  border-radius:50%; border:2px dashed #F59E0B66;
}
.ug-hero h1 { color:var(--text); margin:0 0 .3rem; font-size:2rem; }
.ug-hero p { color:#D1FAE5; margin:0; opacity:.9; }
.ug-hero .grow { flex:1 1 280px; }
.ug-note { color:var(--muted); font-size:.78rem; }

.ug-kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:.8rem; margin:1rem 0; }
.ug-kpi {
  background:var(--surface); border:1px solid var(--line); border-radius:16px;
  padding:.9rem 1rem; transition:border-color .16s, transform .16s;
}
.ug-kpi:hover { border-color:var(--amber); transform:translateY(-2px); }
.ug-kpi .v { color:var(--emerald); font-size:1.8rem; font-weight:800; line-height:1.1; }
.ug-kpi .l { color:var(--muted); font-size:.82rem; }

.ug-card {
  background:var(--surface); border:1px solid var(--line); border-radius:16px;
  padding:1rem 1.15rem; margin:.55rem 0 .25rem; position:relative;
  transition:border-color .16s, transform .16s;
}
.ug-card:hover { border-color:var(--emerald); transform:translateY(-2px); }
.ug-card:before {
  content:""; position:absolute; left:0; top:14px; bottom:14px; width:4px;
  border-radius:0 6px 6px 0; background:var(--emerald);
}
.ug-card.ok:before, .ug-card.good:before { background:var(--emerald); }
.ug-card.warn:before { background:var(--amber); }
.ug-card.bad:before { background:var(--danger); }
.ug-card.off:before { background:var(--muted); }
.ug-card .t { color:var(--text); font-weight:700; font-size:1.05rem; line-height:1.25; margin:0; }
.ug-card .t2 { color:#CBD5E1; font-size:.95rem; margin:.05rem 0 .35rem; }
.ug-card .meta { color:var(--muted); font-size:.86rem; }
.ug-card .row { display:flex; gap:.5rem; flex-wrap:wrap; align-items:center; margin-top:.5rem; }
.ug-card .right { margin-left:auto; text-align:right; }
.ug-card .big { color:var(--amber); font-size:1.45rem; font-weight:800; line-height:1; }

.chip {
  display:inline-block; padding:.12rem .6rem; border:1px solid var(--line); border-radius:999px;
  font-size:.76rem; font-weight:700; background:#1E293B; color:#E2E8F0;
}
.chip.ok, .chip.good { background:#064E3B; border-color:#10B98155; color:#A7F3D0; }
.chip.warn { background:#451A03; border-color:#F59E0B66; color:#FDE68A; }
.chip.bad { background:#450A0A; border-color:#F8717166; color:#FECACA; }
.chip.off { background:#1E293B; color:#CBD5E1; }
.chip.dom { background:#082F49; border-color:#0EA5E966; color:#BAE6FD; }
.chip.code { background:#0B0F19; color:#F8FAFC; font-family:ui-monospace,monospace; }

.ug-meter { height:8px; background:#1E293B; border-radius:999px; overflow:hidden; min-width:90px; }
.ug-meter > i { display:block; height:100%; background:linear-gradient(90deg,var(--emerald),var(--amber)); }

.ug-bars { background:var(--surface); border:1px solid var(--line); border-radius:16px; padding:1rem 1.1rem; }
.ug-bar { display:grid; grid-template-columns:190px 1fr 70px; gap:.6rem; align-items:center; margin:.35rem 0; font-size:.88rem; }
.ug-bar .track { position:relative; height:16px; background:#1E293B; border-radius:8px; }
.ug-bar .fill { height:100%; border-radius:8px; background:#475569; }
.ug-bar.me .fill { background:var(--emerald); }
.ug-bar .mark { position:absolute; top:-4px; bottom:-4px; width:3px; background:var(--amber); border-radius:2px; }
.ug-bar .val { text-align:right; font-weight:700; font-variant-numeric:tabular-nums; }

.ug-table {
  width:100%; border-collapse:separate; border-spacing:0; background:var(--surface);
  border:1px solid var(--line); border-radius:16px; overflow:hidden; font-size:.9rem;
}
.ug-table th { background:#172033; color:var(--text); text-align:left; padding:.6rem .8rem; font-weight:700; vertical-align:top; }
.ug-table td { padding:.55rem .8rem; border-top:1px solid var(--line); vertical-align:top; color:#E2E8F0; }
.ug-table td:first-child { font-weight:700; color:var(--muted); background:#0D1422; width:150px; }
.ug-table td.best { background:#064E3B55; font-weight:700; }

.ug-step { display:flex; gap:.6rem; align-items:center; padding:.45rem 0; }
.ug-step .dot { width:22px; height:22px; border-radius:50%; background:#1E293B; display:grid; place-items:center; font-size:.8rem; font-weight:800; }
.ug-step.done .dot { background:var(--emerald); color:#04130E; }
.ug-alert {
  border-radius:12px; padding:.7rem .9rem; margin:.5rem 0; font-size:.9rem;
  background:#451A03; border:1px solid #F59E0B55; color:#FDE68A;
}
.ug-alert.info { background:#082F49; border-color:#0EA5E966; color:#BAE6FD; }
.ug-foot { color:var(--muted); font-size:.78rem; margin-top:2rem; border-top:1px solid var(--line); padding-top:.8rem; }
.ug-scroll { overflow-x:auto; -webkit-overflow-scrolling:touch; }

div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .ug-auth-marker) {
  max-width:440px; margin-inline:auto;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .ug-filter-marker) {
  padding:1rem; border:1px solid #1E293B; border-radius:16px;
  background:#111827; gap:.5rem;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .ug-pagination-marker) {
  max-width:260px; margin:0 auto;
}

@media (max-width:640px) {
  .block-container { padding:.8rem .8rem 4rem !important; }
  h1 { font-size:1.5rem !important; } h2 { font-size:1.3rem !important; } h3 { font-size:1.1rem !important; }
  .ug-hero { padding:1.1rem; border-radius:18px; justify-content:center; text-align:center; }
  .ug-hero h1 { font-size:1.45rem !important; }
  .ug-hero svg { max-width:190px; }
  .ug-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); gap:.5rem; }
  .ug-kpi .v { font-size:1.35rem; }
  .ug-card { padding:.85rem .9rem; }
  .ug-card .right { margin-left:0; text-align:left; flex:1 1 100%; }
  .ug-bar { grid-template-columns:100px 1fr 56px; font-size:.8rem; gap:.4rem; }
  .ug-table { font-size:.8rem; min-width:520px; }
  .ug-table td:first-child { width:100px; }
  .stButton button, .stDownloadButton button, .stFormSubmitButton button { width:100%; min-height:44px; }
  [data-testid="stHorizontalBlock"] { gap:.4rem !important; }
}
"""

LOGO = """<svg width="38" height="38" viewBox="0 0 48 48" aria-hidden="true">
<circle cx="24" cy="24" r="21" fill="none" stroke="#F59E0B" stroke-width="2.5" stroke-dasharray="3 4"/>
<circle cx="24" cy="24" r="15" fill="#10B981"/>
<path d="M24 9 L29 24 L24 39 L19 24 Z" fill="#F8FAFC"/><path d="M24 9 L29 24 L19 24 Z" fill="#F59E0B"/>
<circle cx="24" cy="24" r="2.4" fill="#0B0F19"/></svg>"""


def h(x) -> str:
    """Échappe toute donnée affichée en HTML (noms, notes de l'élève, etc.)."""
    return html.escape(str(x if x is not None else ""), quote=True)


def brand() -> str:
    return f'<div class="ug-brand">{LOGO}<div><b>UniGuide</b><small>Cap sur ton orientation · Tunisie</small></div></div>'


def chip(text, kind="") -> str:
    return f'<span class="chip {h(kind)}">{h(text)}</span>'


def gauge(score: float, mx: float = 200.0, label="Score global (FG)") -> str:
    """Demi-cercle de jauge en SVG."""
    ratio = max(0.0, min(1.0, score / mx if mx else 0))
    length = 3.14159265 * 80
    return f"""<svg viewBox="0 0 200 125" width="210" role="img" aria-label="{h(label)} {score:.2f} sur {mx:.0f}">
<path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="#ffffff30" stroke-width="14" stroke-linecap="round"/>
<path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="#F59E0B" stroke-width="14" stroke-linecap="round"
 stroke-dasharray="{length * ratio:.1f} {length:.1f}"/>
<text x="100" y="86" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="34" font-weight="800" fill="#F8FAFC">{score:.2f}</text>
<text x="100" y="108" text-anchor="middle" font-family="IBM Plex Sans Arabic,sans-serif" font-size="11" fill="#F8FAFC" opacity=".8">{h(label)} / {mx:.0f}</text></svg>"""


def kpis(items) -> str:
    cells = "".join(f'<div class="ug-kpi"><div class="v">{h(v)}</div><div class="l">{h(l)}</div></div>' for v, l in items)
    return f'<div class="ug-kpis">{cells}</div>'


def alert(text, kind="") -> str:
    return f'<div class="ug-alert {h(kind)}">{h(text)}</div>'


def etab_line(f) -> str:
    return f"{f['etab']} — {f['ville']}"


def card(f, serie=None, score=None, extra_right="", extra_html="") -> str:
    """Carte d'une formation. Si serie+score connus : écart et chances."""
    ref = catalog.score_ref(f, serie) if serie else None
    kind, right = "", ""
    if serie and ref is not None and score is not None:
        diff = score - ref
        _, label, kind = recommender.chance(diff)
        right = (f'<div class="right"><div class="big">{ref:.2f}</div><div class="meta">dernier orienté 2026</div>'
                 f'<div class="meta">écart <b>{diff:+.2f}</b> pts</div></div>')
        badge = chip(label, kind)
    elif serie and ref is None:
        badge = chip(f"Série « {serie} » non orientée en 2026", "off")
        kind = "off"
    else:
        best = min(f["scores"].values())
        right = f'<div class="right"><div class="big">{best:.0f}+</div><div class="meta">seuil mini 2026 (toutes séries)</div></div>'
        badge = ""
    dom = catalog.domaines().get(f["domaine"], "")
    return f"""<div class="ug-card {h(kind)}">
<div style="display:flex;gap:1rem;align-items:flex-start;justify-content:space-between;flex-wrap:wrap">
 <div style="flex:1 1 320px">
  <p class="t">{h(f['filiere'])}</p>
  <p class="t2 ar">{h(f['filiere_ar'])}</p>
  <div class="meta">{h(etab_line(f))}<br>{h(f['univ'])}</div>
 </div>{right}{extra_right}
</div>
<div class="row">{chip(f['code'], 'code')}{chip(dom, 'dom')}{chip(f"{f['type']} · {f['duree']} ans")}{badge}</div>{extra_html}
</div>"""


def relevance_meter(value: int) -> str:
    return f'<div style="display:flex;gap:.5rem;align-items:center"><div class="ug-meter" style="flex:1"><i style="width:{int(value)}%"></i></div><b>{int(value)}/100</b></div>'


def series_bars(f, my_serie=None, my_score=None) -> str:
    """Barres : dernier orienté par série, avec repère rouge = mon score."""
    rows = []
    for s in catalog.SERIES:
        v = f["scores"].get(s)
        if v is None:
            continue
        pct = v / 200 * 100
        mark = ""
        if my_score is not None:
            mark = f'<div class="mark" style="left:{max(0, min(100, my_score / 200 * 100)):.1f}%"></div>'
        me = " me" if s == my_serie else ""
        rows.append(f'<div class="ug-bar{me}"><div>{h(s)}</div><div class="track"><div class="fill" style="width:{pct:.1f}%"></div>{mark}</div>'
                    f'<div class="val">{v:.2f}</div></div>')
    if not rows:
        return ""
    legend = '<div class="ug-note" style="opacity:1">Repère ambre = votre score. Barre émeraude = votre série.</div>' if my_score is not None else ""
    return f'<div class="ug-bars">{"".join(rows)}{legend}</div>'


def domain_bars(scores: dict) -> str:
    dom = catalog.domaines()
    rows = "".join(
        f'<div class="ug-bar me"><div>{h(dom.get(k, k))}</div><div class="track"><div class="fill" style="width:{v:.0f}%"></div></div><div class="val">{v:.0f}</div></div>'
        for k, v in sorted(scores.items(), key=lambda t: -t[1]))
    return f'<div class="ug-bars">{rows}</div>'


def compare_table(items, serie=None, score=None, rel=None) -> str:
    """Tableau de comparaison (items = liste de formations). Met en évidence la meilleure valeur."""
    refs = [catalog.score_ref(f, serie) if serie else None for f in items]
    valid = [r for r in refs if r is not None]
    best_ref = min(valid) if valid else None
    head = "<tr><th></th>" + "".join(f"<th>{h(f['filiere'])}<br><span class='ar' style='font-weight:400'>{h(f['filiere_ar'])}</span></th>" for f in items) + "</tr>"

    def row(label, cells, best_idx=None):
        tds = "".join(f'<td class="{"best" if i == best_idx else ""}">{c}</td>' for i, c in enumerate(cells))
        return f"<tr><td>{h(label)}</td>{tds}</tr>"

    dom = catalog.domaines()
    body = [
        row("Code", [h(f["code"]) for f in items]),
        row("Établissement", [h(f["etab"]) for f in items]),
        row("Ville", [h(f["ville"]) for f in items]),
        row("Université", [h(f["univ"]) for f in items]),
        row("Cursus", [h(f"{f['type']} · {f['duree']} ans") for f in items]),
        row("Domaine", [h(dom.get(f["domaine"], "")) for f in items]),
    ]
    if serie:
        best_i = refs.index(best_ref) if best_ref is not None else None
        body.append(row(f"Dernier orienté ({serie})", [f"{r:.2f}" if r is not None else "—" for r in refs], best_i))
        if score is not None:
            diffs = [(score - r) if r is not None else None for r in refs]
            cells = []
            for d in diffs:
                if d is None:
                    cells.append("Série non orientée")
                else:
                    _, lab, k = recommender.chance(d)
                    cells.append(f"{d:+.2f} pts<br>{chip(lab, k)}")
            vals = [d for d in diffs if d is not None]
            body.append(row("Mon écart", cells, diffs.index(max(vals)) if vals else None))
    if rel:
        body.append(row("Pertinence", [f"{rel.get(f['code'], '—')}/100" if rel.get(f["code"]) is not None else "—" for f in items]))
    body.append(row("Scores par série", ["<br>".join(f"{h(s)} : <b>{v:.2f}</b>" for s, v in f["scores"].items()) for f in items]))
    return f'<div class="ug-scroll"><table class="ug-table">{head}{"".join(body)}</table></div>'


def steps(items) -> str:
    out = "".join(f'<div class="ug-step {"done" if ok else ""}"><div class="dot">{"✓" if ok else i}</div><div>{h(t)}</div></div>'
                  for i, (t, ok) in enumerate(items, 1))
    return out


def detail_table(detail) -> str:
    head = "<tr><th>Matière</th><th>Note</th><th>Coef.</th><th>Points</th></tr>"
    rows = "".join(f"<tr><td>{h(d['matiere'])}</td><td>{d['note']:.2f}</td><td>× {d['coef']:g}</td><td><b>{d['points']:.2f}</b></td></tr>" for d in detail)
    return f'<div class="ug-scroll"><table class="ug-table">{head}{rows}</table></div>'


DISCLAIMER = ("UniGuide est une aide à la décision : il ne remplace pas le portail officiel d'orientation et ne garantit aucune admission. "
              "Les scores 2026 sont ceux du guide « dernier orienté » (filières ayant atteint leur capacité) ; ils varient chaque année. "
              "Vérifiez toujours les conditions et déposez vos vœux sur le canal officiel.")
