import base64
import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import ssl
import time
import urllib.parse

USERNAME_RE = re.compile(r"^[a-z0-9._]{3,24}$")
PBKDF2_ITERATIONS = 100000
TOKEN_TTL_SECONDS = 30 * 24 * 60 * 60
_schema_ready_key = None


def _get_postgres_url():
    for key in ("DATABASE_URL", "POSTGRES_URL", "POSTGRES_PRISMA_URL", "NEON_DATABASE_URL"):
        val = os.environ.get(key, "").strip()
        if val.startswith(("postgres://", "postgresql://")):
            return val
    return ""


def _get_sqlite_path():
    if os.environ.get("VERCEL"):
        return "/tmp/dapurvision.db"
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, "data")
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "dapurvision.db")


def get_storage_mode():
    if _get_postgres_url():
        return "postgres"
    if os.environ.get("VERCEL"):
        return "sqlite-temp"
    return "sqlite"


def _connect():
    pg_url = _get_postgres_url()
    if pg_url:
        import pg8000.dbapi

        parsed = urllib.parse.urlparse(pg_url)
        query = urllib.parse.parse_qs(parsed.query)
        sslmode = (query.get("sslmode") or ["require"])[0].lower()
        ssl_ctx = None
        if sslmode != "disable":
            ssl_ctx = ssl.create_default_context()
        conn = pg8000.dbapi.connect(
            user=urllib.parse.unquote(parsed.username or ""),
            password=urllib.parse.unquote(parsed.password or ""),
            host=parsed.hostname or "localhost",
            port=parsed.port or 5432,
            database=(parsed.path or "").lstrip("/"),
            ssl_context=ssl_ctx,
            timeout=10,
        )
        return conn, "postgres"

    db_path = _get_sqlite_path()
    conn = sqlite3.connect(db_path, timeout=10)
    return conn, "sqlite"


def _ensure_schema_on_conn(conn, kind):
    global _schema_ready_key
    key = (kind, _get_postgres_url() or _get_sqlite_path())
    if _schema_ready_key == key:
        return
    cur = conn.cursor()
    if kind == "postgres":
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_recipes (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                recipe_id TEXT NOT NULL,
                title TEXT NOT NULL,
                recipe_json TEXT NOT NULL,
                saved_at TEXT NOT NULL,
                UNIQUE(user_id, recipe_id)
            )
            """
        )
    else:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                recipe_id TEXT NOT NULL,
                title TEXT NOT NULL,
                recipe_json TEXT NOT NULL,
                saved_at TEXT NOT NULL,
                UNIQUE(user_id, recipe_id),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
    conn.commit()
    _schema_ready_key = key


def ensure_schema():
    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
    finally:
        conn.close()


def hash_password(plain_password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(plain_password, stored_hash):
    try:
        scheme, iter_str, salt, expected_hex = str(stored_hash).split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except (ValueError, TypeError):
        return False

    actual_hex = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(actual_hex, expected_hex)


def _get_token_secret():
    raw = (
        os.environ.get("AUTH_SECRET", "").strip()
        or os.environ.get("GEMINI_API_KEY", "").strip()
        or "dapurvision-local-dev-secret-change-me"
    )
    return hashlib.sha256(raw.encode("utf-8")).digest()


def _b64url_encode(data_bytes):
    return base64.urlsafe_b64encode(data_bytes).decode("ascii").rstrip("=")


def _b64url_decode(text):
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


def create_auth_token(user_dict):
    payload = {
        "uid": int(user_dict["id"]),
        "u": str(user_dict["username"]),
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    encoded = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = _b64url_encode(
        hmac.new(_get_token_secret(), encoded.encode("ascii"), hashlib.sha256).digest()
    )
    return f"{encoded}.{sig}"


def verify_auth_token(token):
    if not token or "." not in token:
        return None
    try:
        encoded, sig = token.strip().split(".", 1)
        expected_sig = _b64url_encode(
            hmac.new(_get_token_secret(), encoded.encode("ascii"), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(sig, expected_sig):
            return None
        payload = json.loads(_b64url_decode(encoded).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _row_to_user(row):
    first_name = str(row[1])
    last_name = str(row[2])
    full_name = f"{first_name} {last_name}".strip()
    return {
        "id": int(row[0]),
        "firstName": first_name,
        "lastName": last_name,
        "fullName": full_name,
        "username": str(row[3]),
        "createdAt": str(row[5]),
    }


def _fetch_saved_recipes_on_conn(conn, kind, user_id):
    cur = conn.cursor()
    ph = "%s" if kind == "postgres" else "?"
    cur.execute(
        f"SELECT recipe_json FROM saved_recipes WHERE user_id = {ph} ORDER BY saved_at DESC",
        (int(user_id),),
    )
    recipes = []
    for row in cur.fetchall():
        try:
            item = json.loads(row[0])
            if isinstance(item, dict) and item.get("id"):
                recipes.append(item)
        except Exception:
            continue
    return recipes


def register_user(first_name, last_name, username, password):
    fn = re.sub(r"\s+", " ", str(first_name or "")).strip()
    ln = re.sub(r"\s+", " ", str(last_name or "")).strip()
    un = str(username or "").strip().lower()
    pw = str(password or "")

    if not fn or len(fn) > 50:
        return None, "Nama depan wajib diisi (maksimal 50 karakter).", 400
    if not ln or len(ln) > 50:
        return None, "Nama belakang wajib diisi (maksimal 50 karakter).", 400
    if not USERNAME_RE.match(un):
        return (
            None,
            "Username harus 3 sampai 24 karakter (huruf kecil, angka, titik, atau garis bawah tanpa spasi).",
            400,
        )
    if len(pw) < 6 or len(pw) > 128:
        return None, "Kata sandi minimal 6 karakter.", 400

    pw_hash = hash_password(pw)
    created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
        cur = conn.cursor()
        if kind == "postgres":
            cur.execute(
                "INSERT INTO users (first_name, last_name, username, password_hash, created_at) "
                "VALUES (%s, %s, %s, %s, %s) RETURNING id, first_name, last_name, username, password_hash, created_at",
                (fn, ln, un, pw_hash, created_at),
            )
            row = cur.fetchone()
        else:
            cur.execute(
                "INSERT INTO users (first_name, last_name, username, password_hash, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (fn, ln, un, pw_hash, created_at),
            )
            row = (cur.lastrowid, fn, ln, un, pw_hash, created_at)
        conn.commit()
    except Exception as exc:
        msg = str(exc).lower()
        if "unique" in msg or "duplicate" in msg or "23505" in msg:
            return None, "Username sudah digunakan. Silakan pilih username lain.", 409
        raise
    finally:
        conn.close()

    user = _row_to_user(row)
    return {
        "user": user,
        "token": create_auth_token(user),
        "savedRecipes": [],
        "storage": get_storage_mode(),
    }, None, 201


def authenticate_user(username, password):
    un = str(username or "").strip().lower()
    pw = str(password or "")
    if not un or not pw:
        return None, "Masukkan username dan kata sandi kamu.", 400

    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
        cur = conn.cursor()
        ph = "%s" if kind == "postgres" else "?"
        cur.execute(
            f"SELECT id, first_name, last_name, username, password_hash, created_at FROM users WHERE username = {ph}",
            (un,),
        )
        row = cur.fetchone()
        if not row or not verify_password(pw, row[4]):
            return None, "Username atau kata sandi tidak sesuai.", 401
        user = _row_to_user(row)
        saved_recipes = _fetch_saved_recipes_on_conn(conn, kind, user["id"])
    finally:
        conn.close()

    return {
        "user": user,
        "token": create_auth_token(user),
        "savedRecipes": saved_recipes,
        "storage": get_storage_mode(),
    }, None, 200


def get_user_from_token(token):
    payload = verify_auth_token(token)
    if not payload:
        return None
    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
        cur = conn.cursor()
        ph = "%s" if kind == "postgres" else "?"
        cur.execute(
            f"SELECT id, first_name, last_name, username, password_hash, created_at FROM users WHERE id = {ph}",
            (int(payload["uid"]),),
        )
        row = cur.fetchone()
    finally:
        conn.close()
    if not row:
        return None
    return _row_to_user(row)


def list_saved_recipes(user_id):
    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
        return _fetch_saved_recipes_on_conn(conn, kind, user_id)
    finally:
        conn.close()


def save_user_recipe(user_id, recipe):
    if not isinstance(recipe, dict) or not str(recipe.get("id", "")).strip():
        return False, "Data resep tidak valid."
    recipe_id = str(recipe["id"]).strip()
    title = str(recipe.get("title", "Resep")).strip() or "Resep"
    recipe_json = json.dumps(recipe, ensure_ascii=False)
    saved_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
        cur = conn.cursor()
        if kind == "postgres":
            cur.execute(
                """
                INSERT INTO saved_recipes (user_id, recipe_id, title, recipe_json, saved_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, recipe_id)
                DO UPDATE SET title = EXCLUDED.title, recipe_json = EXCLUDED.recipe_json, saved_at = EXCLUDED.saved_at
                """,
                (int(user_id), recipe_id, title, recipe_json, saved_at),
            )
        else:
            cur.execute(
                """
                INSERT INTO saved_recipes (user_id, recipe_id, title, recipe_json, saved_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, recipe_id)
                DO UPDATE SET title = excluded.title, recipe_json = excluded.recipe_json, saved_at = excluded.saved_at
                """,
                (int(user_id), recipe_id, title, recipe_json, saved_at),
            )
        conn.commit()
    finally:
        conn.close()
    return True, None


def delete_user_recipe(user_id, recipe_id):
    rid = str(recipe_id or "").strip()
    if not rid:
        return False
    conn, kind = _connect()
    try:
        _ensure_schema_on_conn(conn, kind)
        cur = conn.cursor()
        ph = "%s" if kind == "postgres" else "?"
        cur.execute(
            f"DELETE FROM saved_recipes WHERE user_id = {ph} AND recipe_id = {ph}",
            (int(user_id), rid),
        )
        conn.commit()
    finally:
        conn.close()
    return True
