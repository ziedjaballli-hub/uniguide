"""Couche données (SQLite) : comptes, dossiers, historique, intérêts, vœux, messages.
Sécurité : mots de passe hachés PBKDF2-SHA256 + sel, verrouillage après échecs, code de récupération.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager

DB_PATH = os.environ.get("UNIGUIDE_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uniguide.db"))
ADMIN_EMAIL = os.environ.get("UNIGUIDE_ADMIN_EMAIL", "").strip().lower()
ITER = 200_000
MAX_FAILS, LOCK_SECONDS = 5, 600

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL, pw_salt TEXT NOT NULL,
  rec_hash TEXT NOT NULL, rec_salt TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'eleve', nom TEXT DEFAULT '',
  created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(email TEXT NOT NULL, ts REAL NOT NULL);
CREATE TABLE IF NOT EXISTS dossiers(
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, serie TEXT, annee INTEGER, mode TEXT,
  notes TEXT, fs REAL DEFAULT 0, score REAL, mg REAL, version TEXT, updated REAL);
CREATE TABLE IF NOT EXISTS historique(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, serie TEXT,
  mode TEXT, score REAL, mg REAL, notes TEXT, version TEXT, created REAL);
CREATE TABLE IF NOT EXISTS interets(
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, reponses TEXT, prefs TEXT, updated REAL);
CREATE TABLE IF NOT EXISTS voeux(
  user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, code TEXT, rang INTEGER, note TEXT DEFAULT '',
  created REAL, PRIMARY KEY(user_id, code));
CREATE TABLE IF NOT EXISTS messages(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  sujet TEXT, corps TEXT, created REAL, reponse TEXT DEFAULT '', repondu REAL);
"""

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with conn() as c:
        c.executescript(SCHEMA)


def _hash(secret: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", secret.encode("utf8"), salt, ITER).hex()


def _check(secret: str, salt_hex: str, hash_hex: str) -> bool:
    return hmac.compare_digest(_hash(secret, bytes.fromhex(salt_hex)), hash_hex)


# ------------------------------------------------------------------ comptes
def register(email: str, password: str, nom: str = "") -> str:
    """Crée le compte et retourne le code de récupération (affiché une seule fois)."""
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise ValueError("Adresse email invalide.")
    if len(password or "") < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    salt, rsalt = secrets.token_bytes(16), secrets.token_bytes(16)
    recovery = "-".join(secrets.token_hex(2).upper() for _ in range(4))
    role = "admin" if ADMIN_EMAIL and email == ADMIN_EMAIL else "eleve"
    try:
        with conn() as c:
            c.execute("INSERT INTO users(email,pw_hash,pw_salt,rec_hash,rec_salt,role,nom,created) VALUES(?,?,?,?,?,?,?,?)",
                      (email, _hash(password, salt), salt.hex(), _hash(recovery, rsalt), rsalt.hex(), role,
                       nom.strip()[:60], time.time()))
    except sqlite3.IntegrityError:
        raise ValueError("Un compte existe déjà avec cet email.")
    return recovery


def _locked(c, email) -> bool:
    c.execute("DELETE FROM attempts WHERE ts < ?", (time.time() - LOCK_SECONDS,))
    n = c.execute("SELECT COUNT(*) FROM attempts WHERE email=?", (email,)).fetchone()[0]
    return n >= MAX_FAILS


def login(email: str, password: str):
    """Retourne le dict utilisateur ou lève ValueError (message volontairement générique)."""
    email = (email or "").strip().lower()
    user, locked = None, False
    with conn() as c:
        if _locked(c, email):
            locked = True
        else:
            u = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if u and _check(password or "", u["pw_salt"], u["pw_hash"]):
                c.execute("DELETE FROM attempts WHERE email=?", (email,))
                user = {"id": u["id"], "email": u["email"], "role": u["role"], "nom": u["nom"]}
            else:
                c.execute("INSERT INTO attempts(email,ts) VALUES(?,?)", (email, time.time()))
    # l'exception est levée APRÈS le commit pour que l'échec soit bien enregistré
    if locked:
        raise ValueError("Trop de tentatives. Réessayez dans quelques minutes.")
    if user is None:
        raise ValueError("Email ou mot de passe incorrect.")
    return user


def reset_password(email: str, recovery: str, new_password: str) -> str:
    """Réinitialise avec le code de récupération ; retourne un NOUVEAU code."""
    email = (email or "").strip().lower()
    if len(new_password or "") < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    new_rec, locked = None, False
    with conn() as c:
        if _locked(c, email):
            locked = True
        else:
            u = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if u and _check((recovery or "").strip().upper(), u["rec_salt"], u["rec_hash"]):
                salt, rsalt = secrets.token_bytes(16), secrets.token_bytes(16)
                new_rec = "-".join(secrets.token_hex(2).upper() for _ in range(4))
                c.execute("UPDATE users SET pw_hash=?,pw_salt=?,rec_hash=?,rec_salt=? WHERE id=?",
                          (_hash(new_password, salt), salt.hex(), _hash(new_rec, rsalt), rsalt.hex(), u["id"]))
                c.execute("DELETE FROM attempts WHERE email=?", (email,))
            else:
                c.execute("INSERT INTO attempts(email,ts) VALUES(?,?)", (email, time.time()))
    if locked:
        raise ValueError("Trop de tentatives. Réessayez dans quelques minutes.")
    if new_rec is None:
        raise ValueError("Email ou code de récupération incorrect.")
    return new_rec


def change_password(uid: int, old: str, new: str) -> None:
    if len(new or "") < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    with conn() as c:
        u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not u or not _check(old or "", u["pw_salt"], u["pw_hash"]):
            raise ValueError("Mot de passe actuel incorrect.")
        salt = secrets.token_bytes(16)
        c.execute("UPDATE users SET pw_hash=?,pw_salt=? WHERE id=?", (_hash(new, salt), salt.hex(), uid))


def set_name(uid: int, nom: str) -> None:
    with conn() as c:
        c.execute("UPDATE users SET nom=? WHERE id=?", (nom.strip()[:60], uid))


def delete_account(uid: int) -> None:
    with conn() as c:
        c.execute("DELETE FROM users WHERE id=?", (uid,))


# ------------------------------------------------------------------ dossier
def save_dossier(uid, serie, annee, mode, notes, fs, score, mg, version):
    now = time.time()
    with conn() as c:
        c.execute("""INSERT INTO dossiers(user_id,serie,annee,mode,notes,fs,score,mg,version,updated)
                     VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET serie=excluded.serie,
                     annee=excluded.annee,mode=excluded.mode,notes=excluded.notes,fs=excluded.fs,
                     score=excluded.score,mg=excluded.mg,version=excluded.version,updated=excluded.updated""",
                  (uid, serie, annee, mode, json.dumps(notes), fs, score, mg, version, now))
        c.execute("INSERT INTO historique(user_id,serie,mode,score,mg,notes,version,created) VALUES(?,?,?,?,?,?,?,?)",
                  (uid, serie, mode, score, mg, json.dumps(notes), version, now))


def get_dossier(uid):
    with conn() as c:
        r = c.execute("SELECT * FROM dossiers WHERE user_id=?", (uid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["notes"] = json.loads(d["notes"] or "{}")
    return d


def get_historique(uid, limit=20):
    with conn() as c:
        rows = c.execute("SELECT * FROM historique WHERE user_id=? ORDER BY created DESC LIMIT ?", (uid, limit)).fetchall()
    return [dict(r) for r in rows]


# ------------------------------------------------------------------ intérêts
def save_interets(uid, reponses: dict, prefs: dict):
    with conn() as c:
        c.execute("""INSERT INTO interets(user_id,reponses,prefs,updated) VALUES(?,?,?,?)
                     ON CONFLICT(user_id) DO UPDATE SET reponses=excluded.reponses,prefs=excluded.prefs,
                     updated=excluded.updated""", (uid, json.dumps(reponses), json.dumps(prefs), time.time()))


def get_interets(uid):
    with conn() as c:
        r = c.execute("SELECT * FROM interets WHERE user_id=?", (uid,)).fetchone()
    if not r:
        return {}, {}
    return json.loads(r["reponses"] or "{}"), json.loads(r["prefs"] or "{}")


# ------------------------------------------------------------------ vœux
def voeux_list(uid):
    with conn() as c:
        rows = c.execute("SELECT code,rang,note FROM voeux WHERE user_id=? ORDER BY rang", (uid,)).fetchall()
    return [dict(r) for r in rows]


def voeu_add(uid, code):
    with conn() as c:
        n = c.execute("SELECT COALESCE(MAX(rang),0) FROM voeux WHERE user_id=?", (uid,)).fetchone()[0]
        c.execute("INSERT OR IGNORE INTO voeux(user_id,code,rang,created) VALUES(?,?,?,?)", (uid, code, n + 1, time.time()))


def voeu_remove(uid, code):
    with conn() as c:
        c.execute("DELETE FROM voeux WHERE user_id=? AND code=?", (uid, code))
        rows = c.execute("SELECT code FROM voeux WHERE user_id=? ORDER BY rang", (uid,)).fetchall()
        for i, r in enumerate(rows, 1):
            c.execute("UPDATE voeux SET rang=? WHERE user_id=? AND code=?", (i, uid, r["code"]))


def voeu_move(uid, code, delta):
    """delta=-1 monte, +1 descend."""
    items = voeux_list(uid)
    codes = [i["code"] for i in items]
    if code not in codes:
        return
    i = codes.index(code)
    j = i + delta
    if not 0 <= j < len(codes):
        return
    codes[i], codes[j] = codes[j], codes[i]
    with conn() as c:
        for r, cd in enumerate(codes, 1):
            c.execute("UPDATE voeux SET rang=? WHERE user_id=? AND code=?", (r, uid, cd))


def voeu_note(uid, code, note):
    with conn() as c:
        c.execute("UPDATE voeux SET note=? WHERE user_id=? AND code=?", (note[:300], uid, code))


# ------------------------------------------------------------------ conseil
def message_send(uid, sujet, corps):
    if not sujet.strip() or not corps.strip():
        raise ValueError("Le sujet et le message sont obligatoires.")
    with conn() as c:
        c.execute("INSERT INTO messages(user_id,sujet,corps,created) VALUES(?,?,?,?)",
                  (uid, sujet.strip()[:120], corps.strip()[:2000], time.time()))


def messages_of(uid):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM messages WHERE user_id=? ORDER BY created DESC", (uid,))]


def messages_all():
    with conn() as c:
        rows = c.execute("""SELECT m.*, u.email FROM messages m JOIN users u ON u.id=m.user_id
                            ORDER BY (m.repondu IS NOT NULL), m.created DESC""").fetchall()
    return [dict(r) for r in rows]


def message_reply(mid, reponse):
    with conn() as c:
        c.execute("UPDATE messages SET reponse=?, repondu=? WHERE id=?", (reponse.strip()[:2000], time.time(), mid))


# ------------------------------------------------------------------ admin
def admin_stats():
    with conn() as c:
        q = lambda s: c.execute(s).fetchone()[0]
        return {"comptes": q("SELECT COUNT(*) FROM users"), "dossiers": q("SELECT COUNT(*) FROM dossiers"),
                "voeux": q("SELECT COUNT(*) FROM voeux"),
                "messages_ouverts": q("SELECT COUNT(*) FROM messages WHERE repondu IS NULL")}


def users_all():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT id,email,role,nom,created FROM users ORDER BY created DESC")]


def set_role(uid, role):
    if role not in ("eleve", "conseiller", "admin"):
        raise ValueError("Rôle invalide.")
    with conn() as c:
        c.execute("UPDATE users SET role=? WHERE id=?", (role, uid))
