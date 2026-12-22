"""Extrait le guide des scores SD_TN_2026.pdf -> data/formations.json
Usage: python parse_sd.py SD_TN_2026.pdf data/formations.json"""
import re, sys, json, subprocess, unicodedata

BAC = {
 "آداب": "Lettres",
 "رياضيات": "Mathématiques",
 "علوم تجريبية": "Sciences Expérimentales",
 "إقتصاد وتصرف": "Économie et Gestion",
 "العلوم التقنية": "Sciences Techniques",
 "علوم الإعلامية": "Sciences de l'Informatique",
 "رياضة": "Sport",
}
UNIV = {
 "جامعة تونس": "Université de Tunis",
 "جامعة تونس المنار": "Université de Tunis El Manar",
 "جامعة منوبة": "Université de la Manouba",
 "جامعة قرطاج": "Université de Carthage",
 "جامعة الزيتونة": "Université Ezzitouna",
 "جامعة سوسة": "Université de Sousse",
 "جامعة صفاقس": "Université de Sfax",
 "جامعة جندوبة": "Université de Jendouba",
 "جامعة قابس": "Université de Gabès",
 "جامعة المنستير": "Université de Monastir",
 "جامعة القيروان": "Université de Kairouan",
 "جامعة قفصة": "Université de Gafsa",
 "الإدارة العامة للدراسات التكنولوجية": "Direction Générale des Études Technologiques (ISET)",
}
# mot arabe de ville -> (ville, gouvernorat)
CITY = [
 ("بتونس","Tunis"),("بالمنار","Tunis"),("بقرطاج","Tunis"),("بسيدي الظريف","Tunis"),
 ("ببئر الباي","Ben Arous"),("بزغوان","Zaghouan"),("بمنوبة","Manouba"),("بسيدي ثابت","Ariana"),
 ("بقصر السعيد","Manouba"),("المنوبة","Manouba"),("برادس","Ben Arous"),("ببنزرت","Bizerte"),("بنزرت","Bizerte"),
 ("بنابل","Nabeul"),("بمقرن","Zaghouan"),("بماطر","Bizerte"),("ببرج السدرية","Ben Arous"),("بسكرة","Ariana"),
 ("بالقيروان","Kairouan"),("بسوسة","Sousse"),("بحمام سوسة","Sousse"),("بشط مريم","Sousse"),
 ("بصفاقس","Sfax"),("بقابس","Gabès"),("بمدنين","Médenine"),("بتطاوين","Tataouine"),
 ("بالمنستير","Monastir"),("بالمهدية","Mahdia"),("بالمكنين","Monastir"),
 ("بقفصة","Gafsa"),("بتوزر","Tozeur"),("بالكاف","Le Kef"),("بجندوبة","Jendouba"),("بباجة","Béja"),
 ("بطبرقة","Jendouba"),("بسليانة","Siliana"),("بمجاز الباب","Béja"),("بسيدي بوزيد","Sidi Bouzid"),
 ("بالقصرين","Kasserine"),("بسبيطلة","Kasserine"),("بقبلي","Kébili"),("بجربة","Médenine"),
 ("بالشرقية","Ariana"),("قصر هلال","Monastir"),("بقليبية","Nabeul"),("بدرمش","Tunis"),
]

def norm(t):
    t = unicodedata.normalize("NFKC", t)
    return re.sub("[‪-‮‎‏]", "", t)

def city_of(inst, univ):
    for k, v in CITY:
        if k in inst: return v
    if "قرطاج" in inst: return "Tunis"
    if "بتونس" in inst: return "Tunis"
    return {"Université de Tunis":"Tunis","Université de Tunis El Manar":"Tunis","Université de la Manouba":"Manouba",
            "Université de Carthage":"Tunis","Université Ezzitouna":"Tunis","Université de Sousse":"Sousse",
            "Université de Sfax":"Sfax","Université de Jendouba":"Jendouba","Université de Gabès":"Gabès",
            "Université de Monastir":"Monastir","Université de Kairouan":"Kairouan","Université de Gafsa":"Gafsa"}.get(univ,"Tunis")

def main(pdf, out):
    txt = norm(subprocess.run(["pdftotext","-layout",pdf,"-"],capture_output=True,text=True).stdout)
    univ = inst = code = name = None
    rows, bad = [], []
    for raw in txt.split("\n"):
        s = raw.strip()
        if not s or "مجموع آخر موجه" in s or "طاقة استيعابها" in s: continue
        if s.startswith("المجموع") and "الشعبة" in s: continue
        if re.fullmatch(r"2026|\d+\s*-\s*\d+", s) or re.fullmatch(r"2026\s+\d+\s*-\s*84", s): continue
        if s in UNIV: univ = UNIV[s]; continue
        m = re.match(r"^(\d+(?:\.\d+)?)\s+(\S.*?)(?:\s+(\d{5})\s*(.+))?$", s)
        if m:
            score, rest, c, n = m.groups()
            rest = rest.strip()
            if rest not in BAC:
                bad.append(s); continue
            if c: code, name = c, n.strip()
            rows.append(dict(univ=univ, etab=inst, code=code, filiere=name, bac=BAC[rest], score=float(score)))
        else:
            if re.match(r"^\d+(\.\d+)?$", s): bad.append(s); continue
            inst = s
    # regrouper par filière
    d = {}
    for r in rows:
        k = (r["univ"], r["etab"], r["code"])
        e = d.setdefault(k, dict(code=r["code"], univ=r["univ"], etab_ar=r["etab"], filiere_ar=r["filiere"],
                                 ville=city_of(r["etab"], r["univ"]), scores={}))
        e["scores"][r["bac"]] = r["score"]
    res = list(d.values())
    json.dump(res, open(out,"w",encoding="utf8"), ensure_ascii=False, indent=1)
    print(len(rows), "lignes de score |", len(res), "filières |", len(bad), "lignes non reconnues")
    for b in bad[:20]: print("  ?", b)

main(sys.argv[1], sys.argv[2])
