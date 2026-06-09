"""
OCR — קריאת תעודת זהות
========================
קורא תמונת ת.ז. עם Gemini Vision ומחזיר dict עם שדות ממולאים.
קריאת AI אחת בלבד — רזה ויעיל.
"""
import time
from google import genai
from google.genai import types
from typing import Dict

# Try models in order; fall back when one is overloaded (503) or unavailable.
# (Only current, valid model names — gemini-1.5-flash now 404s on this API.)
MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]


def _generate_with_fallback(client, parts):
    """Call Gemini, retrying on 503 and falling back across models. Raises last error."""
    last_err = None
    for model in MODELS:
        for attempt in range(2):
            try:
                return client.models.generate_content(model=model, contents=parts)
            except Exception as e:
                last_err = e
                msg = str(e).lower()
                transient = ("503" in msg or "unavailable" in msg or "overloaded" in msg
                             or "high demand" in msg or "429" in msg)
                if transient and attempt == 0:
                    time.sleep(0.8)      # brief backoff, then one retry on same model
                    continue
                break                    # non-transient or retry used -> next model
    raise last_err if last_err else RuntimeError("Gemini call failed")


def _convert_heic(data: bytes) -> bytes:
    """iPhone HEIC/HEIF → JPEG (Gemini can't read HEIC). Returns original on failure."""
    if len(data) > 12 and data[4:8] == b"ftyp" and data[8:12] in (
        b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1", b"heif"
    ):
        try:
            import io, pillow_heif
            from PIL import Image
            pillow_heif.register_heif_opener()
            img = Image.open(io.BytesIO(data)).convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=85)
            return buf.getvalue()
        except Exception as e:
            print(f"[ocr] HEIC convert failed: {e}")
    return data

EXPECTED_FIELDS = [
    "first_name",
    "last_name",
    "id_number",
    "birth_date",
    "gender",
    "father_name",
    "mother_name",
    "grandfather_name",
    "city",
    "street",
    "house_number",
]

# Fields that indicate each side of the ID
FRONT_FIELDS  = {"first_name", "last_name", "id_number", "birth_date"}
BACK_FIELDS   = {"gender", "father_name", "mother_name", "grandfather_name"}
APPENDIX_FIELDS = {"city", "street", "house_number"}

PROMPT = """אתה עוזר לקריאת תעודות זהות ישראליות.
בתמונה יש אחד מהאפשרויות הבאות:
- צד קדמי של ת.ז. (שם, מספר, תאריך לידה)
- צד אחורי של ת.ז. (שם אב, שם אם, שם סב, מין)
- ספח ת.ז. (כתובת מגורים)

חלץ את כל השדות הקיימים בתמונה בפורמט הזה:

first_name: <שם פרטי>
last_name: <שם משפחה>
id_number: <מספר ת.ז. — 9 ספרות בלבד>
birth_date: <תאריך לידה בפורמט dd/mm/yyyy>
gender: <זכר או נקבה>
father_name: <שם האב>
mother_name: <שם האם>
grandfather_name: <שם הסב>
city: <עיר מגורים>
street: <רחוב>
house_number: <מספר בית>

אם שדה לא קיים בתמונה — השאר ריק לחלוטין (אל תמציא דבר).
ענה רק בפורמט הזה, ללא טקסט נוסף."""


def parse_gemini_response(raw: str) -> Dict[str, str]:
    """Parse Gemini text response into a dict. Missing fields → empty string."""
    result = {k: "" for k in EXPECTED_FIELDS}
    for line in raw.splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if key in result:
                result[key] = value
    return result


def extract_id_fields(image_bytes: bytes, api_key: str) -> Dict[str, str]:
    """
    Send ID card image to Gemini Vision, return extracted fields.
    Returns dict with empty strings on failure (never raises).
    """
    empty = {k: "" for k in EXPECTED_FIELDS}
    try:
        client = genai.Client(api_key=api_key)
        image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[PROMPT, image_part],
        )
        return parse_gemini_response(response.text)
    except Exception:
        return empty


def extract_id_fields(images, api_key: str) -> dict:
    """
    Accept either:
      - bytes: single image (backward-compat with existing tests)
      - dict of {side: bytes}: multiple images, results merged
    Runs Gemini OCR on each image, merges results (non-empty values win).
    Returns flat dict of field_name → value.
    """
    # Normalize: bytes → dict
    if isinstance(images, (bytes, bytearray)):
        images = {"front": images}
    merged = {k: "" for k in EXPECTED_FIELDS}

    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        print(f"[ocr] Client error: {e}")
        return merged

    def _ocr_side(item):
        side, img_bytes = item
        if not img_bytes:
            return {}
        img_bytes = _convert_heic(img_bytes)   # iPhone HEIC → JPEG
        mime = "image/jpeg"
        if img_bytes[:4] == b'%PDF':
            mime = "application/pdf"
        elif img_bytes[:4] == b'\x89PNG':
            mime = "image/png"
        elif img_bytes[:4] in (b'\x00\x00\x01\x00', b'RIFF'):
            mime = "image/webp"
        try:
            part = types.Part.from_bytes(data=img_bytes, mime_type=mime)
            response = _generate_with_fallback(client, [PROMPT, part])
            return parse_gemini_response(response.text)
        except Exception as e:
            print(f"[ocr] Gemini error on {side}: {e}")
            return {}

    # Run all sides concurrently — cuts latency ~3x vs sequential
    from concurrent.futures import ThreadPoolExecutor
    items = [(s, b) for s, b in images.items() if b]
    with ThreadPoolExecutor(max_workers=max(1, len(items))) as ex:
        for side_fields in ex.map(_ocr_side, items):
            for k, v in side_fields.items():
                if v and not merged.get(k):
                    merged[k] = v
    return merged
