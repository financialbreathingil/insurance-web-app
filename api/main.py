"""
Insurance Web App — FastAPI Backend
"""
import os, uuid, smtplib, tempfile, zipfile
from datetime import datetime
from pathlib import Path
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
SMTP_HOST  = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT  = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER  = os.getenv("SMTP_USER", "")
SMTP_PASS  = os.getenv("SMTP_PASS", "")

from db import db as get_db
from ocr import extract_id_fields
from pdf_filler import fill_all_forms

app = FastAPI(title="Insurance Web App API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Helpers ────────────────────────────────────────────────────────────────────

def _agent_or_404(slug: str) -> dict:
    agent = get_db().get_agent(slug)
    if not agent:
        raise HTTPException(404, f"Agent '{slug}' not found")
    return agent

def _sub_or_404(sub_id: str) -> dict:
    sub = get_db().get_submission(sub_id)
    if not sub:
        raise HTTPException(404, "Submission not found")
    return sub

# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}

# ── Agent ─────────────────────────────────────────────────────────────────────

SAFE_AGENT_FIELDS = {"slug","first_name","last_name","agency_name","phone","logo_url","license_number"}

@app.get("/api/agents/{slug}")
def get_agent(slug: str):
    agent = _agent_or_404(slug)
    return {k: v for k, v in agent.items() if k in SAFE_AGENT_FIELDS}

@app.get("/api/agents/{slug}/submissions")
def list_submissions(slug: str):
    agent = _agent_or_404(slug)
    return get_db().list_submissions(agent["id"])

# ── OCR ───────────────────────────────────────────────────────────────────────

@app.post("/api/submissions/ocr")
async def ocr_upload(
    agent_slug: str        = Form(...),
    front:      UploadFile = File(None),
    back:       UploadFile = File(None),
    appendix:   UploadFile = File(None),
):
    agent = _agent_or_404(agent_slug)

    images: dict[str, bytes] = {}
    for label, upload in [("front", front), ("back", back), ("appendix", appendix)]:
        if upload and upload.filename:
            images[label] = await upload.read()

    if not images:
        raise HTTPException(400, "No images uploaded")

    fields: dict = {}
    try:
        fields = extract_id_fields(images, api_key=GEMINI_KEY)
    except Exception as e:
        print(f"[ocr] {e}")

    sub_id = str(uuid.uuid4())
    get_db().create_submission(sub_id, agent["id"], fields)
    return {"submission_id": sub_id, "fields": fields}


# ── Incremental (resumable) ID upload — survives mobile page reloads ───────────
# Each side is saved to the server the instant it's picked, so a tab reload never
# loses earlier uploads. Only the draft_id needs to live in the browser.

def _draft_dir(draft_id: str) -> Path:
    return Path(tempfile.gettempdir()) / "id_uploads" / draft_id


@app.post("/api/submissions/draft")
async def draft_upload(
    agent_slug: str        = Form(...),
    side:       str        = Form(...),
    draft_id:   str        = Form(None),
    file:       UploadFile = File(...),
):
    _agent_or_404(agent_slug)
    if side not in ("front", "back", "appendix"):
        raise HTTPException(400, "invalid side")
    if not draft_id:
        draft_id = str(uuid.uuid4())
    d = _draft_dir(draft_id)
    d.mkdir(parents=True, exist_ok=True)
    (d / "agent.txt").write_text(agent_slug)
    (d / f"{side}.bin").write_bytes(await file.read())
    sides = sorted(p.stem for p in d.glob("*.bin"))
    return {"draft_id": draft_id, "uploaded_sides": sides}


@app.get("/api/submissions/draft/{draft_id}")
def draft_status(draft_id: str):
    d = _draft_dir(draft_id)
    sides = sorted(p.stem for p in d.glob("*.bin")) if d.exists() else []
    return {"draft_id": draft_id, "uploaded_sides": sides}


@app.post("/api/submissions/draft/{draft_id}/run-ocr")
def draft_run_ocr(draft_id: str):
    d = _draft_dir(draft_id)
    if not d.exists():
        raise HTTPException(404, "draft not found")
    agent_slug = (d / "agent.txt").read_text().strip() if (d / "agent.txt").exists() else ""
    agent = _agent_or_404(agent_slug)
    images = {p.stem: p.read_bytes() for p in d.glob("*.bin")}
    if not images:
        raise HTTPException(400, "no images in draft")
    fields = {}
    try:
        fields = extract_id_fields(images, api_key=GEMINI_KEY)
    except Exception as e:
        print(f"[ocr] {e}")
    sub_id = str(uuid.uuid4())
    get_db().create_submission(sub_id, agent["id"], fields)
    ocr_ok = any(str(v).strip() for v in fields.values())
    return {"submission_id": sub_id, "fields": fields, "ocr_ok": ocr_ok}


# ── Form ──────────────────────────────────────────────────────────────────────

class FormPayload(BaseModel):
    fields: dict

@app.post("/api/submissions/{sub_id}/form")
def save_form(sub_id: str, payload: FormPayload):
    _sub_or_404(sub_id)
    first = payload.fields.get("first_name", "")
    last  = payload.fields.get("last_name", "")
    get_db().update_submission(sub_id,
        form_fields=payload.fields,
        client_name=f"{first} {last}".strip(),
        status="pending_signature")
    return {"ok": True}

# ── Client signature ──────────────────────────────────────────────────────────

class SignPayload(BaseModel):
    signature: str

@app.post("/api/submissions/{sub_id}/sign")
def client_sign(sub_id: str, payload: SignPayload):
    sub   = _sub_or_404(sub_id)
    agent = get_db().get_agent_by_id(sub["agent_id"]) if hasattr(get_db(), "get_agent_by_id") \
            else _get_agent_for_sub(sub)

    get_db().update_submission(sub_id,
        client_signature=payload.signature,
        status="pending_agent",
        client_signed_at=datetime.utcnow().isoformat())

    try:
        _generate_and_notify(sub_id, sub, agent, payload.signature)
    except Exception as e:
        print(f"[sign] non-fatal: {e}")

    return {"ok": True}

def _get_agent_for_sub(sub: dict) -> dict:
    """Get agent record for a submission."""
    d = get_db()
    if hasattr(d, '_client'):  # Supabase
        r = d._client.table("agents").select("*").eq("id", sub["agent_id"]).execute()
        return r.data[0] if r.data else {}
    elif hasattr(d, '_conn'):  # SQLite
        row = d._conn.execute("SELECT * FROM agents WHERE id=?", (sub["agent_id"],)).fetchone()
        return dict(row) if row else {}
    return {}

# ── PDF download ──────────────────────────────────────────────────────────────

@app.get("/api/submissions/{sub_id}/pdfs")
def download_pdfs(sub_id: str):
    sub   = _sub_or_404(sub_id)
    paths = sub.get("pdf_paths") or []
    if not paths:
        raise HTTPException(404, "PDFs not yet generated")
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in paths:
            if os.path.exists(p):
                zf.write(p, Path(p).name)
    return FileResponse(tmp.name, media_type="application/zip",
                        filename=f"טפסים_{sub.get('client_name','לקוח')}.zip")

# ── Internal helpers ──────────────────────────────────────────────────────────

def _build_pdf_data(fields: dict) -> dict:
    c = fields
    return {
        "client": {
            "first_name":        c.get("first_name", ""),
            "last_name":         c.get("last_name", ""),
            "id_number":         c.get("id_number", ""),
            "birth_date":        c.get("birth_date", ""),
            "gender":            c.get("gender", ""),
            "marital_status":    c.get("marital_status", ""),
            "mobile":            c.get("mobile", ""),
            "email":             c.get("email", ""),
            "employment_status": c.get("employment_status", "שכיר"),
            "address": {
                "city":         c.get("city", ""),
                "street":       c.get("street", ""),
                "house_number": c.get("house_number", ""),
                "apartment":    c.get("apartment", ""),
                "postal_code":  c.get("postal_code", ""),
            },
        },
        "employer": {
            "name":    c.get("employer_name", ""),
            "address": c.get("employer_address", ""),
            "phone":   c.get("employer_phone", ""),
            "id":      c.get("employer_id", ""),
        },
        "investment": {
            "track_code":             c.get("track_code", "456"),
            "management_fee_percent": c.get("management_fee", "0.5"),
        },
        "account": {
            "bank_name":    c.get("bank_name", ""),
            "bank_branch":  c.get("bank_branch", ""),
            "bank_account": c.get("bank_account", ""),
            "funds_source": c.get("funds_source", "משכורת"),
        },
        "kyc": {"rejected_before": False},
    }


def _generate_and_notify(sub_id: str, sub: dict, agent: dict, sig_b64: str):
    fields = {}
    fields.update(sub.get("ocr_fields") or {})
    fields.update(sub.get("form_fields") or {})

    data       = _build_pdf_data(fields)
    agent_data = {k: agent.get(k, "") for k in
                  ("first_name","last_name","license_number","company_agent_number","agency_name","phone","email")}

    out_dir   = tempfile.mkdtemp()
    pdf_filenames = fill_all_forms(data, agent_data, out_dir)
    valid = [os.path.join(out_dir, fn) for fn in pdf_filenames
             if os.path.exists(os.path.join(out_dir, fn))]

    get_db().update_submission(sub_id, pdf_paths=valid)

    agent_email = agent.get("email", "")
    client_name = data["client"]["first_name"] + " " + data["client"]["last_name"]
    if agent_email and SMTP_USER and SMTP_PASS:
        _send_email(
            to=agent_email,
            subject=f"טפסים חדשים — {client_name.strip()}",
            body=f"הלקוח {client_name.strip()} מילא וחתם.\nמצורפים הטפסים לחתימתך.",
            attachments=valid,
        )


def _send_email(to, subject, body, attachments):
    msg = MIMEMultipart()
    msg["From"] = SMTP_USER; msg["To"] = to; msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))
    for path in attachments:
        with open(path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{Path(path).name}"')
        msg.attach(part)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.ehlo(); s.starttls(); s.login(SMTP_USER, SMTP_PASS)
        s.sendmail(SMTP_USER, to, msg.as_string())
