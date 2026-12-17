import os
import sqlite3
import secrets
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, request, redirect, url_for, render_template_string, flash, session, abort

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "votes.db")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-me")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS votes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                voter_name TEXT NOT NULL,
                voter_code TEXT NOT NULL UNIQUE,
                choice TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

init_db()

STYLE = """
<style>
body{font-family:Arial,sans-serif;background:#f4f6f8;margin:0;color:#17202a}
.wrap{max-width:680px;margin:35px auto;padding:18px}
.card{background:white;border-radius:16px;padding:24px;box-shadow:0 5px 22px #0001}
h1{text-align:center;margin-top:0;color:#146c43}
.muted{color:#667085;text-align:center}
.count{font-size:42px;font-weight:800;text-align:center;color:#146c43;margin:18px}
.progress{height:12px;background:#e8edf0;border-radius:20px;overflow:hidden}
.bar{height:100%;background:#20a464;width:var(--pct)}
input,button{box-sizing:border-box;width:100%;padding:13px;margin:8px 0;border-radius:9px;border:1px solid #ccd3d8;font-size:16px}
button,.btn{background:#146c43;color:white;border:0;cursor:pointer;text-decoration:none;display:block;text-align:center;padding:13px;border-radius:9px;margin-top:12px}
.note{font-size:13px;color:#667085;line-height:1.5}
.alert{background:#fff3cd;padding:10px;border-radius:8px;margin:10px 0}
table{width:100%;border-collapse:collapse}td,th{padding:9px;border-bottom:1px solid #eee;text-align:left}
</style>
"""

HOME = STYLE + """
<div class="wrap"><div class="card">
<h1>🏆 ENZO VOTE</h1>
<p class="muted">Soutiens Enzo en participant une seule fois.</p>
<div class="count">{{ total }} vote{{ '' if total == 1 else 's' }} / objectif 100</div>
<div class="progress"><div class="bar" style="--pct:{{ pct }}%"></div></div>
<p class="muted">{{ pct }} % de l’objectif atteint</p>
<form method="post" action="/vote">
<label>Ton nom</label><input name="name" maxlength="60" required placeholder="Ton prénom">
<label>Code de participation fourni par l’organisateur</label>
<input name="code" maxlength="80" required placeholder="Code unique">
<input type="hidden" name="choice" value="ENZO">
<button type="submit">Voter pour ENZO</button>
</form>
<p class="note">Chaque code ne peut être utilisé qu’une seule fois. Ne partage pas ton code. Ce site recueille des votes volontaires; il ne modifie pas les sondages natifs de WhatsApp.</p>
<a class="btn" href="https://wa.me/?text={{ share_text|urlencode }}">Partager sur WhatsApp</a>
</div></div>
"""

SUCCESS = STYLE + """
<div class="wrap"><div class="card"><h1>Merci !</h1>
<p class="muted">Ton vote pour ENZO a bien été enregistré.</p>
<a class="btn" href="/">Retour</a></div></div>
"""

LOGIN = STYLE + """
<div class="wrap"><div class="card"><h1>Administration</h1>
<form method="post"><input type="password" name="password" placeholder="Mot de passe admin" required>
<button>Se connecter</button></form></div></div>
"""

ADMIN = STYLE + """
<div class="wrap"><div class="card"><h1>Tableau de bord — ENZO</h1>
<div class="count">{{ total }} votes / objectif 100</div>
<div class="progress"><div class="bar" style="--pct:{{ pct }}%"></div></div>
<p class="muted">{{ pct }} % de l’objectif atteint</p>
<h3>Créer des codes de participation</h3>
<form method="post" action="/admin/codes">
<label>Nombre de codes à créer (1 à 500)</label><input type="number" name="quantity" min="1" max="500" value="10" required>
<button>Générer les codes</button></form>
{% if codes %}<div class="alert"><b>Codes générés — copie-les et distribue un code par participant :</b><br>{{ codes|join(', ') }}</div>{% endif %}
<h3>Votes enregistrés</h3>
<table><tr><th>Participant</th><th>Choix</th><th>Date (UTC)</th></tr>
{% for v in votes %}<tr><td>{{ v['voter_name'] }}</td><td>{{ v['choice'] }}</td><td>{{ v['created_at'] }}</td></tr>{% endfor %}
</table>
<p><a href="/admin/logout">Déconnexion</a></p>
</div></div>
"""

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.get("/")
def home():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0]
    pct = min(100, round(total))
    share_text = "Je participe au vote pour ENZO : " + (PUBLIC_URL or request.url_root.rstrip("/"))
    return render_template_string(HOME, total=total, pct=pct, share_text=share_text)

@app.post("/vote")
def vote():
    name = request.form.get("name", "").strip()[:60]
    code = request.form.get("code", "").strip()
    if not name or not code:
        flash("Nom et code requis.")
        return redirect(url_for("home"))
    try:
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            code_row = conn.execute("SELECT used FROM issued_codes WHERE code=?", (code,)).fetchone()
            if code_row is None:
                return "Code invalide. Demande un code à l’organisateur.", 403
            if code_row["used"]:
                return "Ce code a déjà été utilisé. Chaque code permet un seul vote.", 409
            conn.execute("UPDATE issued_codes SET used=1 WHERE code=?", (code,))
            conn.execute(
                "INSERT INTO votes(voter_name,voter_code,choice,created_at) VALUES(?,?,?,?)",
                (name, code, "ENZO", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
            )
    except sqlite3.IntegrityError:
        return "Ce code a déjà été utilisé. Chaque code permet un seul vote.", 409
    return render_template_string(SUCCESS)

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if session.get("admin"):
        return redirect(url_for("admin_dashboard"))
    if request.method == "POST":
        if secrets.compare_digest(request.form.get("password", ""), ADMIN_PASSWORD):
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        return "Mot de passe incorrect.", 401
    return render_template_string(LOGIN)

@app.get("/admin/dashboard")
@admin_required
def admin_dashboard():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0]
        votes = conn.execute("SELECT voter_name, choice, created_at FROM votes ORDER BY id DESC LIMIT 200").fetchall()
    return render_template_string(ADMIN, total=total, pct=min(100, round(total)), votes=votes, codes=[])

@app.post("/admin/codes")
@admin_required
def create_codes():
    try:
        quantity = max(1, min(500, int(request.form.get("quantity", "10"))))
    except ValueError:
        quantity = 10
    codes = [secrets.token_urlsafe(9) for _ in range(quantity)]
    # Codes are stored as unused records, then converted into votes on submission.
    # A separate table makes each generated code single-use.
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS issued_codes
                     (code TEXT PRIMARY KEY, used INTEGER NOT NULL DEFAULT 0)""")
        conn.executemany("INSERT INTO issued_codes(code,used) VALUES(?,0)", [(c,) for c in codes])
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0]
        votes = conn.execute("SELECT voter_name, choice, created_at FROM votes ORDER BY id DESC LIMIT 200").fetchall()
    return render_template_string(ADMIN, total=total, pct=min(100, round(total)), votes=votes, codes=codes)

@app.get("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
