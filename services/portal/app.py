"""Meridian Logistics partner portal.

Implements Stages 1-2 of the range (docs/DESIGN.md §7.3).

Stage 1 — parameterless-query SQLi auth bypass on the agent login. The
vulnerable statement is scoped to ``portal_users`` (agents only) and returns a
row *id* that is then re-read with a bound query. This keeps control F1: neither
``OR 1=1`` nor a ``UNION`` can set role or reach the ``staff`` table, so the
bypass only ever yields an agent session. Staff/admin auth is a separate,
parameterized, hashed path and is not injectable.

Stage 2 — stored XSS in shipment notes. A note body is escaped in the agent's
own view, but rendered unescaped in the supervisor review queue that the admin
bot opens on a timer. The web flag lives behind the admin session (F2), so a
plain GET never reveals it: a payload must steal the supervisor cookie (not
HttpOnly) or act within the bot's session (e.g. fetch an admin-only page).
"""
import logging
import os
import re
import socket
import sqlite3
from functools import wraps
from logging.handlers import RotatingFileHandler

from flask import (Flask, Response, abort, g, redirect, render_template,
                   render_template_string, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

IMAGE_MAGIC = (b"GIF89a", b"GIF87a")

HERE = os.path.dirname(os.path.abspath(__file__))

# Attack indicators used only to tag the audit log (not for input filtering —
# the app stays deliberately vulnerable; this just gives the SIEM a signal).
SQLI_RE = re.compile(r"('|--|/\*|\bUNION\b|\bSELECT\b|\bOR\b\s+\d|\bAND\b\s+\d)", re.I)
XSS_RE = re.compile(r"(<\s*script|onerror\s*=|onload\s*=|javascript:|<\s*img|<\s*svg|document\.cookie)", re.I)

# Structured audit log shipped to the Wazuh manager (agent-dmz.conf reads
# /var/log/meridian/portal.log as syslog). Lines are tagged "meridian-portal"
# so the decoder/rules (local_rules.xml 100100+) pick them up.
_AUDIT_PATH = os.environ.get("PORTAL_AUDIT_LOG", "/var/log/meridian/portal.log")


def _build_audit_logger():
    log = logging.getLogger("meridian.portal.audit")
    log.setLevel(logging.INFO)
    log.propagate = False
    if not log.handlers:
        fmt = logging.Formatter(
            f"%(asctime)s {socket.gethostname()} meridian-portal: %(message)s",
            datefmt="%b %d %H:%M:%S",
        )
        try:
            os.makedirs(os.path.dirname(_AUDIT_PATH), exist_ok=True)
            h = RotatingFileHandler(_AUDIT_PATH, maxBytes=5_000_000, backupCount=3)
        except OSError:
            h = logging.StreamHandler()  # fall back; never crash the request path
        h.setFormatter(fmt)
        log.addHandler(h)
    return log


_AUDIT = _build_audit_logger()


def _q(v):
    """Quote a value for the audit line (collapse quotes/newlines, cap length)."""
    return '"' + str(v).replace('"', "'").replace("\n", " ")[:160] + '"'


def _req_src():
    xff = (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    return xff or (request.remote_addr or "-")


def _req_ua():
    return (request.headers.get("User-Agent") or "-").replace("\n", " ")[:200]


def _audit(line):
    try:
        _AUDIT.info(line)
    except Exception:  # noqa: BLE001 — logging must never break the app
        pass


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("PORTAL_SECRET_KEY", "change-me-in-build"),
        DATABASE=os.environ.get("PORTAL_DB", os.path.join(HERE, "instance", "portal.db")),
        WEB_FLAG=os.environ.get("WEB_FLAG", "MERIDIAN{web_REPLACE}"),
        ADMIN_USER=os.environ.get("PORTAL_ADMIN_USER", "s.whitfield"),
        ADMIN_PASSWORD=os.environ.get("PORTAL_ADMIN_PASSWORD", "change-me-in-build"),
        # Intentional (Stage 2): the session cookie is readable by JavaScript so
        # a stored-XSS payload can exfiltrate it.
        SESSION_COOKIE_HTTPONLY=False,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    upload_dir = os.path.join(os.path.dirname(app.config["DATABASE"]), "uploads")
    os.makedirs(upload_dir, exist_ok=True)

    # ---- database helpers ----
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def _close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as fh:
            db.executescript(fh.read())
        # The supervisor account is the "modern" hashed path; set it from config.
        db.execute(
            "UPDATE staff SET username = ?, password_hash = ? WHERE id = 1",
            (app.config["ADMIN_USER"],
             generate_password_hash(app.config["ADMIN_PASSWORD"])),
        )
        db.commit()

    @app.cli.command("init-db")
    def _init_db_command():
        init_db()
        print("Initialized portal database.")

    if not os.path.exists(app.config["DATABASE"]):
        with app.app_context():
            init_db()

    # ---- auth ----
    def requires(role):
        def decorator(view):
            @wraps(view)
            def wrapped(*args, **kwargs):
                if "user" not in session:
                    return redirect(url_for("login", next=request.path))
                if session.get("role") != role:   # F2/F6: server-side gate
                    abort(403)
                if role == "admin":
                    ua = _req_ua()
                    # Browsers (and the HeadlessChrome review bot) send "Mozilla";
                    # python-requests/curl/wget/Go-http do not -> flag a tool/replay.
                    replay = " replay=1" if "Mozilla" not in ua else ""
                    _audit(f"event=admin_access path={_q(request.path)} "
                           f"src={_req_src()} ua={_q(ua)}{replay}")
                return view(*args, **kwargs)
            return wrapped
        return decorator

    def _safe_next(default):
        nxt = request.args.get("next", "")
        return nxt if nxt.startswith("/") else default

    # ---- public pages ----
    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/track", methods=["GET", "POST"])
    def track():
        code = request.values.get("code", "").strip()
        result = None
        if code:
            result = get_db().execute(
                "SELECT code, status, origin, destination, eta FROM shipments WHERE code = ?",
                (code,),
            ).fetchone()
        return render_template("track.html", code=code, result=result)

    @app.route("/robots.txt")
    def robots():
        body = ("User-agent: *\n"
                "Disallow: /portal/\n"
                "Disallow: /admin/\n"
                "Disallow: /static/legacy/\n")
        return Response(body, mimetype="text/plain")

    # ---- Stage 1: agent login (vulnerable) + staff login (safe) ----
    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            username = request.form.get("username", "")
            password = request.form.get("password", "")
            db = get_db()
            injected = bool(SQLI_RE.search(username) or SQLI_RE.search(password))
            sqli = " sqli=1" if injected else ""

            # VULNERABLE: string-built, no bound parameters. Scoped to the
            # agents-only table and selects just the id (control F1).
            query = (
                "SELECT id FROM portal_users "
                "WHERE username = '%s' AND password = '%s'" % (username, password)
            )
            try:
                row = db.execute(query).fetchone()
            except sqlite3.Error:
                row = None

            if row:
                agent = db.execute(
                    "SELECT username, display_name FROM portal_users WHERE id = ?",
                    (row[0],),
                ).fetchone()
                if agent:
                    session.clear()
                    session["user"] = agent["username"]
                    session["role"] = "agent"
                    session["display"] = agent["display_name"]
                    outcome = "bypass" if injected else "success"
                    _audit(f"event=login outcome={outcome} user={_q(username)} "
                           f"src={_req_src()} ua={_q(_req_ua())}{sqli}")
                    return redirect(_safe_next(url_for("portal")))

            # Staff path: parameterized and hashed — not injectable.
            staff = db.execute(
                "SELECT username, password_hash FROM staff WHERE username = ?",
                (username,),
            ).fetchone()
            if staff and check_password_hash(staff["password_hash"], password):
                session.clear()
                session["user"] = staff["username"]
                session["role"] = "admin"
                session["display"] = "Supervisor"
                _audit(f"event=login outcome=success user={_q(username)} "
                       f"src={_req_src()} ua={_q(_req_ua())}{sqli}")
                return redirect(_safe_next(url_for("admin_review")))

            outcome = "sqli" if injected else "fail"
            _audit(f"event=login outcome={outcome} user={_q(username)} "
                   f"src={_req_src()} ua={_q(_req_ua())}{sqli}")
            error = "We couldn't sign you in. Check your credentials and try again."
        return render_template("login.html", error=error)

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    # ---- agent portal ----
    @app.route("/portal")
    @requires("agent")
    def portal():
        shipments = get_db().execute(
            "SELECT * FROM shipments ORDER BY updated_at DESC"
        ).fetchall()
        return render_template("portal.html", shipments=shipments)

    @app.route("/portal/shipment/<code>")
    @requires("agent")
    def shipment(code):
        db = get_db()
        ship = db.execute("SELECT * FROM shipments WHERE code = ?", (code,)).fetchone()
        if not ship:
            abort(404)
        notes = db.execute(
            "SELECT * FROM notes WHERE shipment_id = ? ORDER BY created_at DESC",
            (ship["id"],),
        ).fetchall()
        return render_template("shipment.html", ship=ship, notes=notes)

    @app.route("/portal/shipment/<code>/notes", methods=["POST"])
    @requires("agent")
    def add_note(code):
        db = get_db()
        ship = db.execute("SELECT id FROM shipments WHERE code = ?", (code,)).fetchone()
        if not ship:
            abort(404)
        body = request.form.get("body", "").strip()
        if body:
            db.execute(
                "INSERT INTO notes (shipment_id, author, body, reviewed, created_at) "
                "VALUES (?, ?, ?, 0, datetime('now'))",
                (ship["id"], session["user"], body),
            )
            db.commit()
            xss = 1 if XSS_RE.search(body) else 0
            _audit(f"event=note_create ship={_q(code)} xss={xss} "
                   f"src={_req_src()} ua={_q(_req_ua())}")
        return redirect(url_for("shipment", code=code))

    # ---- supervisor area (admin session only) ----
    @app.route("/admin/review")
    @requires("admin")
    def admin_review():
        db = get_db()
        notes = db.execute(
            "SELECT n.id, n.author, n.body, n.created_at, s.code AS shipment_code "
            "FROM notes n JOIN shipments s ON s.id = n.shipment_id "
            "WHERE n.reviewed = 0 ORDER BY n.created_at DESC"
        ).fetchall()
        # Surface each new note once.
        if notes:
            db.executemany(
                "UPDATE notes SET reviewed = 1 WHERE id = ?",
                [(n["id"],) for n in notes],
            )
            db.commit()
        # Template renders note bodies unescaped (Stage 2 stored XSS).
        return render_template("admin_review.html", notes=notes)

    @app.route("/admin/dashboard")
    @requires("admin")
    def admin_dashboard():
        stats = {
            "open": get_db().execute(
                "SELECT COUNT(*) FROM shipments WHERE status != 'Delivered'"
            ).fetchone()[0],
            "pending_review": get_db().execute(
                "SELECT COUNT(*) FROM notes WHERE reviewed = 0"
            ).fetchone()[0],
        }
        return render_template("admin_dashboard.html", stats=stats,
                               build_token=app.config["WEB_FLAG"])

    # Stage 3: label-template upload + preview.
    # F2: admin session only (via requires). F7: the preview below is the ONLY
    # render_template_string sink in the application.
    @app.route("/admin/upload", methods=["GET", "POST"])
    @requires("admin")
    def admin_upload():
        error = None
        if request.method == "POST":
            f = request.files.get("template")
            data = f.read() if f else b""
            if not data:
                error = "Choose a template file to upload."
            elif data[:6] not in IMAGE_MAGIC:
                error = "Only image templates are accepted."
            else:
                name = secure_filename(f.filename) or "template.gif"
                with open(os.path.join(upload_dir, name), "wb") as fh:
                    fh.write(data)
                return redirect(url_for("admin_preview", name=name))
        files = sorted(os.listdir(upload_dir))
        return render_template("admin_upload.html", files=files, error=error)

    @app.route("/admin/preview/<name>")
    @requires("admin")
    def admin_preview(name):
        path = os.path.join(upload_dir, secure_filename(name))
        if not os.path.isfile(path):
            abort(404)
        content = open(path, "rb").read().decode("latin-1")
        # The template is rendered so the supervisor can preview the label.
        rendered = render_template_string(content)
        return render_template("admin_preview.html", name=name, rendered=rendered)

    @app.errorhandler(403)
    def _e403(_):
        return render_template("error.html", code=403, msg="You don't have access to that."), 403

    @app.errorhandler(404)
    def _e404(_):
        return render_template("error.html", code=404, msg="That page could not be found."), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
