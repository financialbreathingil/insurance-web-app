"""
OCR — קריאת תעודת זהות
========================
קורא תמונת ת.ז. עם Gemini Vision ומחזיר dict עם שדות ממולאים.
קריאת AI אחת בלבד — רזה ויעיל.
"""
from google import genai
from google.genai import types
from typing import Dict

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
        for side, img_bytes in images.items():
            if not img_bytes:
                continue
            # Detect mime type from magic bytes
            mime = "image/jpeg"
            if img_bytes[:4] == b'\x89PNG':
                mime = "image/png"
            elif img_bytes[:4] in (b'\x00\x00\x01\x00', b'RIFF'):
                mime = "image/webp"

            image_part = types.Part.from_bytes(data=img_bytes, mime_type=mime)
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[PROMPT, image_part],
                )
                side_fields = parse_gemini_response(response.text)
                # Merge: only overwrite if we got a non-empty value
                for k, v in side_fields.items():
                    if v and not merged.get(k):
                        merged[k] = v
            except Exception as e:
                print(f"[ocr] Gemini error on {side}: {e}")
    except Exception as e:
        print(f"[ocr] Client error: {e}")
    return merged
