"""
db.py — Database abstraction layer.
Uses Supabase when env vars are set; falls back to local SQLite for dev/testing.
"""
import os, json, sqlite3, uuid
from datetime import datetime
from pathlib import Path

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# ── Supabase backend ──────────────────────────────────────────────────────────
class SupabaseDB:
    def __init__(self):
        from supabase import create_client
        self._client = create_client(SUPABASE_URL, SUPABASE_KEY)

    def get_agent(self, slug: str):
        r = self._client.table("agents").select("*").eq("slug", slug).execute()
        return r.data[0] if r.data else None

    def get_submission(self, sub_id: str):
        r = self._client.table("submissions").select("*").eq("id", sub_id).execute()
        return r.data[0] if r.data else None

    def list_submissions(self, agent_id: str):
        r = self._client.table("submissions") \
                        .select("id,status,client_name,created_at") \
                        .eq("agent_id", agent_id) \
                        .order("created_at", desc=True).execute()
        return r.data

    def create_submission(self, sub_id, agent_id, ocr_fields):
        self._client.table("submissions").insert({
            "id": sub_id, "agent_id": agent_id, "status": "filling",
            "ocr_fields": ocr_fields, "created_at": datetime.utcnow().isoformat(),
        }).execute()

    def update_submission(self, sub_id, **kwargs):
        self._client.table("submissions").update(kwargs).eq("id", sub_id).execute()


# ── SQLite fallback (dev / no Supabase) ──────────────────────────────────────
_DB_PATH = Path(os.getenv("SQLITE_PATH", "/tmp/insurance_dev.db"))

class SQLiteDB:
    def __init__(self):
        self._conn = sqlite3.connect(str(_DB_PATH), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._migrate()

    def _migrate(self):
        self._conn.executescript("""
        CREATE TABLE IF NOT EXISTS agents (
            id TEXT PRIMARY KEY,
            slug TEXT UNIQUE NOT NULL,
            first_name TEXT, last_name TEXT,
            license_number TEXT, company_agent_number TEXT,
            agency_name TEXT, phone TEXT, email TEXT, logo_url TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS submissions (
            id TEXT PRIMARY KEY,
            agent_id TEXT,
            status TEXT DEFAULT 'filling',
            ocr_fields TEXT,
            form_fields TEXT,
            client_name TEXT,
            client_signature TEXT,
            client_signed_at TEXT,
            pdf_paths TEXT,
            created_at TEXT
        );
        INSERT OR IGNORE INTO agents
          (id, slug, first_name, last_name, license_number, agency_name, email, phone)
        VALUES
          ('dev-agent-1','dev-agent','סוכן','פיתוח','99999','סוכנות פיתוח','dev@local.test','050-0000000');
        """)
        self._conn.commit()

    def _row_to_dict(self, row):
        if row is None:
            return None
        d = dict(row)
        for k in ("ocr_fields", "form_fields", "pdf_paths"):
            if d.get(k) and isinstance(d[k], str):
                try:
                    d[k] = json.loads(d[k])
                except Exception:
                    pass
        return d

    def get_agent(self, slug):
        row = self._conn.execute("SELECT * FROM agents WHERE slug=?", (slug,)).fetchone()
        return self._row_to_dict(row)

    def get_submission(self, sub_id):
        row = self._conn.execute("SELECT * FROM submissions WHERE id=?", (sub_id,)).fetchone()
        return self._row_to_dict(row)

    def list_submissions(self, agent_id):
        rows = self._conn.execute(
            "SELECT id,status,client_name,created_at FROM submissions WHERE agent_id=? ORDER BY created_at DESC",
            (agent_id,)).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def create_submission(self, sub_id, agent_id, ocr_fields):
        self._conn.execute(
            "INSERT INTO submissions (id,agent_id,status,ocr_fields,created_at) VALUES (?,?,?,?,?)",
            (sub_id, agent_id, "filling", json.dumps(ocr_fields), datetime.utcnow().isoformat()))
        self._conn.commit()

    def update_submission(self, sub_id, **kwargs):
        for k in ("ocr_fields","form_fields","pdf_paths"):
            if k in kwargs and isinstance(kwargs[k], (dict,list)):
                kwargs[k] = json.dumps(kwargs[k])
        sets = ", ".join(f"{k}=?" for k in kwargs)
        vals = list(kwargs.values()) + [sub_id]
        self._conn.execute(f"UPDATE submissions SET {sets} WHERE id=?", vals)
        self._conn.commit()


# ── Factory ────────────────────────────────────────────────────────────────────
def get_db():
    if SUPABASE_URL and SUPABASE_KEY:
        try:
            return SupabaseDB()
        except Exception as e:
            print(f"[db] Supabase init failed ({e}), falling back to SQLite")
    return SQLiteDB()

# Singleton instance
_db = None
def db():
    global _db
    if _db is None:
        _db = get_db()
    return _db
