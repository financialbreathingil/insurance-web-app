"""
PDF Filler — ממלא טפסי כלל אוטומטית
======================================
משתמש ב-PyMuPDF להחדרת טקסט לתוך הטפסים הסרוקים.
"""

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None
import os
import datetime
from bidi.algorithm import get_display

# Hebrew-capable font (Rubik, OFL) — fixes the "...." dots that appear when the
# default PDF font (helv) has no Hebrew glyphs.
FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Rubik.ttf")
try:
    _RUBIK = fitz.Font(fontfile=FONT_PATH) if fitz else None
except Exception:
    _RUBIK = None


def _has_hebrew(s):
    return any("֐" <= ch <= "׿" for ch in str(s))


def _draw_text(page, text, rect, align="right", size=9):
    """Draw Hebrew/Latin text with Rubik + bidi, baseline sitting on the line."""
    raw = str(text)
    if not raw:
        return
    disp = get_display(raw) if _has_hebrew(raw) else raw
    sz = size
    tl = _RUBIK.text_length(disp, fontsize=sz) if _RUBIK else len(disp) * sz * 0.5
    max_w = rect.width - 3
    if max_w > 0 and tl > max_w:
        sz = max(6, sz * max_w / tl)
        tl = _RUBIK.text_length(disp, fontsize=sz) if _RUBIK else tl
    if align == "center":
        x = rect.x0 + (rect.width - tl) / 2
    else:
        x = rect.x1 - 2 - tl
    if x < rect.x0:
        x = rect.x0
    page.insert_font(fontname="RB", fontfile=FONT_PATH)
    page.insert_text((x, rect.y1 - 4), disp, fontname="RB", fontsize=sz, color=(0, 0, 0))


# ===== מיפוי שדות לכל טופס =====
# (page, x, y) — קואורדינטות בנקודות (72 נקודות = 1 אינץ')
# x מימין לשמאל (RTL), y מלמעלה למטה

FORM_HAZDAMUT    = "forms/clal/הצטרפות כלל.pdf"
FORM_KYC         = "forms/clal/הכר את הלקוח.pdf"
FORM_B2          = "forms/clal/ב2.pdf"
FORM_FATCA       = "forms/clal/FATCA_CRS.pdf"
FORM_MUTAVIM     = "forms/clal/מינוי_מוטבים.pdf"
FORM_TASHLUM     = "forms/clal/אמצעי_תשלום_הרשאה.pdf"
FORM_NAHANE      = "forms/clal/שאלון_נהנה_נאמנות.pdf"

FONT_SIZE = 9
FONT_COLOR = (0, 0, 0)  # שחור


def add_text(page, text, x, y, size=FONT_SIZE, color=FONT_COLOR):
    """Add Hebrew text at (x, y) using Rubik + bidi (Hebrew-safe)."""
    if not text:
        return
    raw = str(text)
    disp = get_display(raw) if _has_hebrew(raw) else raw
    page.insert_font(fontname="RB", fontfile=FONT_PATH)
    page.insert_text((x, y), disp, fontsize=size, color=color, fontname="RB")


def fill_hazdamut(data, agent, output_path):
    """ממלא טופס הצטרפות לקרן השתלמות — widget-based, RTL-safe."""
    doc = fitz.open(FORM_HAZDAMUT)
    page1 = doc[0]
    c = data.get("client", {})
    addr = c.get("address", {})
    inv = data.get("investment", {})
    acc = data.get("account", {})
    a = data.get("employer", {})
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    # ── Page 1 — client details ───────────────────────────────────────────────
    sw = lambda fn, val, **kw: _set_widget(page1, fn, val, **kw)

    sw("FirstName",  c.get("first_name", ""))
    sw("LastName",   c.get("last_name", ""))
    sw("PID",        c.get("id_number", ""))
    sw("BirthDate",  c.get("birth_date", ""))
    sw("City",       addr.get("city", ""))
    sw("StreetName", addr.get("street", ""))
    sw("HouseNumber",addr.get("house_number", ""))
    sw("AptNumber",  addr.get("apartment", ""))
    sw("ZipCode",    addr.get("postal_code", ""))
    sw("CellPhoneNumber", c.get("mobile", ""))
    sw("EmailAddress",    c.get("email", ""))
    sw("EmployerName",    a.get("name", ""))
    sw("EmployerAddress", a.get("address", ""))
    sw("EmployerPhone",   a.get("phone", ""))
    sw("HetPay",          a.get("id", ""))

    # Gender checkboxes (two: זכר, נקבה)
    gender_widgets = [w for w in page1.widgets() if w.field_name == "Gender"]
    gender_order   = ["זכר", "נקבה"]
    g = c.get("gender", "")
    for i, w in enumerate(gender_widgets):
        if i < len(gender_order) and gender_order[i] == g:
            w.field_value = True
        else:
            w.field_value = False
        w.update()

    # FamilyStatus checkboxes (5: רווק, נשוי, גרוש, אלמן, ידוע בציבור)
    fs_widgets = [w for w in page1.widgets() if w.field_name == "FamilyStatus"]
    fs_order   = ["רווק", "נשוי", "גרוש", "אלמן", "ידוע בציבור"]
    ms = c.get("marital_status", "")
    for i, w in enumerate(fs_widgets):
        w.field_value = (i < len(fs_order) and fs_order[i] == ms)
        w.update()

    # Employment status checkboxes (4: שכיר, עצמאי, שכיר בעל שליטה, עצמאי באמצעות מעסיק)
    es_widgets = [w for w in page1.widgets() if w.field_name == "RecievingPlanClientStatus"]
    es_order   = ["שכיר", "עצמאי", "שכיר בעל שליטה", "עצמאי באמצעות מעסיק"]
    es = c.get("employment_status", "")
    for i, w in enumerate(es_widgets):
        w.field_value = (i < len(es_order) and es_order[i] == es)
        w.update()

    # Investment track — set FundPercentage widget for chosen track to "100%"
    track_code = inv.get("track_code", "456")
    fund_field = f"FundPercentage[{track_code}],P"
    _set_widget(page1, fund_field, "100", align_right=False)

    # ── Page 2 — agent + dates ────────────────────────────────────────────────
    if len(doc) > 1:
        page2 = doc[1]
        sw2 = lambda fn, val, **kw: _set_widget(page2, fn, val, **kw)
        sw2("AgentName",   f"{agent.get('first_name','')} {agent.get('last_name','')}".strip())
        sw2("AgentPID",    agent.get("license_number", ""))
        sw2("AgentNumber", agent.get("company_agent_number", ""))
        sw2("SuchnutnTypeName", agent.get("agency_name", ""))
        # Fill all Date widgets on page 2
        for w in page2.widgets():
            if w.field_name == "Date" and w.field_type_string == "Text":
                w.field_value = today
                w.text_align  = 2
                w.update()

    doc.save(output_path)
    doc.close()
    return output_path



def fill_kyc(data, agent, output_path):
    """ממלא שאלון הכר את הלקוח."""
    doc = fitz.open(FORM_KYC)
    page = doc[0]
    c = data.get("client", {})
    acc = data.get("account", {})
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    # תאריך
    add_text(page, today, 100, 100)

    # פרטים אישיים
    add_text(page, c.get("last_name",""),   480, 195)
    add_text(page, c.get("first_name",""),  370, 195)
    add_text(page, c.get("id_number",""),   200, 195)

    # מעמד תעסוקתי
    employment_map = {
        "שכיר": (75, 248), "עצמאי": (160, 248),
        "גמלאי": (240, 248), "אינו מועסק": (320, 248),
        "סטודנט": (400, 248)
    }
    es = c.get("employment_status","")
    if es in employment_map:
        x, y = employment_map[es]
        add_text(page, "X", x, y, size=10)

    # תושב חוץ
    if not c.get("is_foreign_resident", False):
        add_text(page, "X", 480, 300, size=10)  # לא
    else:
        add_text(page, "X", 510, 300, size=10)  # כן

    # איש ציבור
    if not c.get("is_public_figure", False):
        add_text(page, "X", 480, 390, size=10)  # לא

    # מקור כספים — עמוד 2
    if len(doc) > 1:
        page2 = doc[1]
        funds_map = {
            "משכורת": (480, 130), "חסכונות": (400, 130),
            "קצבה": (320, 130), "פיצויים": (240, 130),
            "ירושה": (160, 130), "מתנה": (80, 130)
        }
        fs = acc.get("funds_source","")
        if fs in funds_map:
            x, y = funds_map[fs]
            add_text(page2, "X", x, y, size=10)

    # הצהרות — עמוד 4
    if len(doc) > 3:
        page4 = doc[3]
        add_text(page4, f"{c.get('first_name','')} {c.get('last_name','')}", 300, 130)
        add_text(page4, c.get("id_number",""), 150, 130)
        add_text(page4, today, 100, 450)

    doc.save(output_path)
    doc.close()
    return output_path


def fill_b2(data, agent, output_path):
    """ממלא טופס הרשאה מתמשכת ב2 — widget-based, RTL-safe."""
    doc = fitz.open(FORM_B2)
    page1 = doc[0]
    c = data.get("client", {})
    addr = c.get("address", {})
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    sw = lambda fn, val, **kw: _set_widget(page1, fn, val, **kw)

    # מייפה הכוח (לקוח)
    sw("HetPeyMosdi", "כלל פניה וגמל בע\"מ")
    sw("FullName",    f"{c.get('first_name','')} {c.get('last_name','')}".strip())
    sw("PID",         c.get("id_number", ""))
    full_addr = f"{addr.get('street','')} {addr.get('house_number','')}, {addr.get('city','')}".strip(", ")
    sw("Address", full_addr)

    # מיופה הכוח (סוכן)
    agent_full = f"{agent.get('first_name','')} {agent.get('last_name','')}".strip()
    sw("SuchnutnTypeName", agent_full)
    sw("SuchnutTypeID",    agent.get("license_number", ""))
    sw("AgencyPhoneNumber", agent.get("phone", ""))
    sw("AgencyEmail",       agent.get("email", ""))

    # סוכן ביטוח פנסיוני checkbox (2nd of AgentTypeBox)
    agent_type_widgets = [w for w in page1.widgets() if w.field_name == "AgentTypeBox"]
    for i, w in enumerate(agent_type_widgets):
        w.field_value = (i == 1)  # index 1 = סוכן ביטוח פנסיוני
        w.update()

    # ── Page 2 — validity + signature block ──────────────────────────────────
    if len(doc) > 1:
        page2 = doc[1]
        sw2 = lambda fn, val, **kw: _set_widget(page2, fn, val, **kw)

        # תוקף 10 שנים — first ValidityPermission checkbox
        vp_widgets = [w for w in page2.widgets() if w.field_name == "ValidityPermission"]
        for i, w in enumerate(vp_widgets):
            w.field_value = (i == 0)
            w.update()

        # Agent name + dates
        sw2("AgentName", agent_full)
        for w in page2.widgets():
            if w.field_name == "Date" and w.field_type_string == "Text":
                w.field_value = today
                w.text_align  = 2
                w.update()

    doc.save(output_path)
    doc.close()
    return output_path



def _set_widget(page, field_name: str, value, align_right: bool = True, fontsize: float = None):
    """Set a PDF form widget by field name. Handles text, checkbox, radio.
    align_right=True sets RTL/right alignment for Hebrew text fields.
    fontsize overrides the field's default font size when provided.
    """
    for widget in page.widgets():
        if widget.field_name == field_name:
            if widget.field_type_string in ("Text", "ComboBox"):
                # Draw with Rubik (Hebrew-safe) instead of setting the field value,
                # which the viewer would render in helv and show "...." for Hebrew.
                _draw_text(page, value, widget.rect, align="right", size=fontsize or FONT_SIZE)
            elif widget.field_type_string == "CheckBox":
                widget.field_value = bool(value)
                widget.update()
            return True
    return False


def _set_all_pages(doc, field_name: str, value):
    """Set widget across all pages of a document."""
    for page in doc:
        _set_widget(page, field_name, value)


def fill_fatca_crs(data, agent, output_path):
    """ממלא טופס FATCA/CRS — הצהרה עצמית של יחיד."""
    doc = fitz.open(FORM_FATCA)
    page = doc[0]
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    _set_widget(page, "FirstName",          data.get("first_name", ""))
    _set_widget(page, "LastName",           data.get("last_name", ""))
    _set_widget(page, "PID",                data.get("id_number", ""))
    _set_widget(page, "CellPhoneNumber",    data.get("mobile", ""))
    _set_widget(page, "EmailAddress",       data.get("email", ""))
    _set_widget(page, "FirstNameEnglish",   data.get("first_name_en", ""))
    _set_widget(page, "LastNameEnglish",    data.get("last_name_en", ""))
    _set_widget(page, "FullAdressEnglish",  data.get("address_en", ""))
    _set_widget(page, "Date",               today)

    # FATCA — US citizen / tax resident
    is_us_citizen       = str(data.get("is_us_citizen", "לא")).lower() in ("כן", "yes", "true", "1")
    is_us_tax_resident  = str(data.get("is_us_tax_resident", "לא")).lower() in ("כן", "yes", "true", "1")

    # AmericaT = US citizen (כן/לא checkboxes appear twice)
    for w in page.widgets():
        if w.field_name == "AmericaT":
            # first occurrence = כן, second = לא  (based on x position: lower x = לא in RTL)
            is_yes_box = w.rect[0] > 340  # כן box is to the right in RTL layout
            w.field_value = is_us_citizen if is_yes_box else (not is_us_citizen)
            w.update()
        if w.field_name == "AmericaE":
            is_yes_box = w.rect[0] > 340
            w.field_value = is_us_tax_resident if is_yes_box else (not is_us_tax_resident)
            w.update()

    # CRS — foreign tax residency
    is_foreign_tax = str(data.get("is_foreign_tax_resident", "לא")).lower() in ("כן", "yes", "true", "1")
    for w in page.widgets():
        if w.field_name == "NationalityTax":
            is_yes_box = w.rect[0] > 265
            w.field_value = is_foreign_tax if is_yes_box else (not is_foreign_tax)
            w.update()

    if is_foreign_tax:
        _set_widget(page, "LineCountry1", data.get("foreign_tax_country", ""))
        _set_widget(page, "LineTin1",     data.get("foreign_tin", ""))

    doc.save(output_path)
    doc.close()
    return output_path


def fill_mutavim(data, agent, output_path):
    """ממלא טופס מינוי מוטבים בקופת גמל."""
    doc = fitz.open(FORM_MUTAVIM)
    page0 = doc[0]
    page1 = doc[1]
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    # פרטי העמית
    _set_widget(page0, "FirstName",    data.get("first_name", ""))
    _set_widget(page0, "LastName",     data.get("last_name", ""))
    _set_widget(page0, "PID",          data.get("id_number", ""))
    _set_widget(page0, "BirthDate",    data.get("birth_date", ""))

    # מין
    gender = data.get("gender", "")
    for w in page0.widgets():
        if w.field_name == "Gender":
            is_male_box = w.rect[1] < 335
            w.field_value = (gender == "זכר") if is_male_box else (gender == "נקבה")
            w.update()  # checkbox — no text align needed

    # מצב משפחתי
    marital = data.get("marital_status", "")
    marital_map = {"רווק": 0, "נשוי": 1, "גרוש": 2, "אלמן": 3, "ידוע בציבור": 4}
    marital_widgets = [w for w in page0.widgets() if w.field_name == "FamilyStatus"]
    if marital in marital_map:
        idx = marital_map[marital]
        for i, w in enumerate(marital_widgets):
            w.field_value = (i == idx)
            w.update()

    # מוטבים — עד 6
    for i in range(1, 7):
        prefix = f"beneficiary_{i}_"
        suffix = str(i)
        fn = data.get(f"{prefix}first_name", "")
        if not fn:
            break
        _set_widget(page0, f"FirstNameBeneficiary{suffix}",    fn)
        _set_widget(page0, f"LastNameBeneficiary{suffix}",     data.get(f"{prefix}last_name", ""))
        _set_widget(page0, f"PIDBeneficiary{suffix}",          data.get(f"{prefix}id", ""))
        _set_widget(page0, f"BirthDateBeneficiary{suffix}",    data.get(f"{prefix}birth_date", ""))
        _set_widget(page0, f"FullAddressBeneficiary{suffix}",  data.get(f"{prefix}address", ""))
        _set_widget(page0, f"BeneficiaryRelation{suffix}",     data.get(f"{prefix}relation", ""))
        _set_widget(page0, f"Beneficiarypercentage{suffix}",   data.get(f"{prefix}share", ""))

    # עמוד 2 — פרטי בעל רישיון
    # AgentName appears twice: once in table row (y≈438), once in declaration (y≈512)
    # AgentPID = מס' בעל רישיון | AgentNumber = מס' סוכן בחברה (optional)
    agent_full = agent.get("name", "")
    for w in page1.widgets():
        if w.field_name == "AgentName":
            _draw_text(page1, agent_full, w.rect, align="right")

    _set_widget(page1, "AgentPID",    agent.get("license", ""))
    _set_widget(page1, "AgentNumber", agent.get("company_number", ""))

    # Date — two fields: y≈355 (approvals section) and y≈561 (agent signature)
    for w in page1.widgets():
        if w.field_name == "Date":
            w.field_value = today
            w.text_align = 2
            w.update()

    # העדפת תקשורת — דיגיטלי כברירת מחדל
    _set_widget(page1, "DigitalMethods", True)

    doc.save(output_path)
    doc.close()
    return output_path


def fill_tashlum(data, agent, output_path):
    """ממלא טופס אמצעי תשלום + הרשאה לחיוב חשבון."""
    doc = fitz.open(FORM_TASHLUM)
    page0 = doc[0]
    page1 = doc[1]
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    full_name = f"{data.get('first_name', '')} {data.get('last_name', '')}"

    # עמוד 1 — פרטי עמית + בחירת קרן
    _set_widget(page0, "FullName",      full_name)
    _set_widget(page0, "PID",           data.get("id_number", ""))
    _set_widget(page0, "AccountNumber", data.get("fund_account_number", ""))

    # סוג קרן — checkboxes (Check Box4=פנסיה, Box5=השתלמות, Box6=תמר, Box7=בר, Box8=גמל לעתיד)
    fund_map = {
        "פנסיה":       "Check Box4",
        "השתלמות":     "Check Box5",
        "תמר":         "Check Box6",
        "בר":          "Check Box7",
        "גמל לעתיד":   "Check Box8",
    }
    fund_type = data.get("fund_type", "השתלמות")
    for fund, field in fund_map.items():
        _set_widget(page0, field, fund == fund_type)

    # עמוד 2 — בנק + חיוב חשבון
    # Date — שלושה שדות עם שמות זהים, גדלים שונים:
    #   y≈111 (h=16) — תאריך בראש הטופס
    #   y≈584 (h=10) — תאריך קטן ליד חתימת לקוח
    #   y≈612 (h=17) — ביום (אימות זהות סוכן)
    # מגדירים fontsize לפי גובה השדה, כולם מיושרים ימין
    for w in page1.widgets():
        if w.field_name == "Date":
            h = w.rect[3] - w.rect[1]
            w.field_value = today
            w.text_align = 2
            w.text_fontsize = 10 if h >= 14 else 7  # שדה קטן = גופן קטן
            w.update()

    _set_widget(page1, "BankNameCode",      data.get("bank_code", ""),        fontsize=9)
    _set_widget(page1, "BankBranchCode",    data.get("bank_branch", ""),      fontsize=9)
    _set_widget(page1, "BankAccountNumber", data.get("bank_account_number",""),fontsize=9)
    _set_widget(page1, "BankName",          data.get("bank_name", ""),        fontsize=9)
    _set_widget(page1, "BankBranch",        data.get("bank_branch_name", ""), fontsize=9)
    _set_widget(page1, "BankAddress",       data.get("bank_branch_address",""),fontsize=9)

    # בעל חשבון — שם ות.ז. ימין, גופן אחיד
    _set_widget(page1, "BankAccOwner",    full_name,                     fontsize=10)
    _set_widget(page1, "PIDBankAccOwner", data.get("id_number", ""),     fontsize=10)

    # כתובת — גופן 9 אחיד לכולם (כמו הרצל)
    _set_widget(page1, "BAOStreetName",  data.get("street", ""),       fontsize=9)
    _set_widget(page1, "BAOHouseNumber", data.get("house_number", ""), fontsize=9)
    _set_widget(page1, "BAOCity",        data.get("city", ""),         fontsize=9)
    _set_widget(page1, "BAOZipCode",     data.get("postal_code", ""),  fontsize=9)

    # פרטי הסוכן
    _set_widget(page1, "AgentName",     agent.get("name", ""),    fontsize=10)
    _set_widget(page1, "AgentNumber",   agent.get("license", ""), fontsize=10)
    # ישראל ישראלי בהופיע בפני הלקוח — ימין
    _set_widget(page1, "ClientFullName", full_name,               fontsize=10)

    doc.save(output_path)
    doc.close()
    return output_path


def fill_nahane(data, agent, output_path):
    """ממלא שאלון גורם נהנה/נאמנות."""
    doc = fitz.open(FORM_NAHANE)
    page = doc[0]
    today = datetime.datetime.now().strftime("%d/%m/%Y")

    _set_widget(page, "FirstName", data.get("first_name", ""))
    _set_widget(page, "LastName",  data.get("last_name", ""))
    _set_widget(page, "PID",       data.get("id_number", ""))

    # Date — מצמיד לשורה: מזיז את ה-widget מטה וימינה, גופן 14
    for w in page.widgets():
        if w.field_name == "Date" and w.rect[1] > 500:  # רק שדה חתימה (y>500), לא הכותרת
            r = w.rect
            # הרחב שדה ימינה (x1 גדול יותר) וקצת למטה
            w.rect = fitz.Rect(r.x0 - 10, r.y0 + 4, r.x1 + 10, r.y1 + 4)
            w.field_value = today
            w.text_align = 2
            w.text_fontsize = 14
            w.update()

    # מוטב 1 (נהנה ראשי)
    ben1_name = data.get("beneficiary_1_first_name", "") + " " + data.get("beneficiary_1_last_name", "")
    _set_widget(page, "EnjoyerCompany1",   ben1_name.strip())
    _set_widget(page, "EnjoyerPID1",       data.get("beneficiary_1_id", ""))
    _set_widget(page, "EnjoyerBirthDate1", data.get("beneficiary_1_birth_date", ""))
    _set_widget(page, "EnjoyerAdress1",    data.get("beneficiary_1_address", ""))

    # מוטב 2
    ben2_name = data.get("beneficiary_2_first_name", "") + " " + data.get("beneficiary_2_last_name", "")
    if ben2_name.strip():
        _set_widget(page, "EnjoyerCompany2",   ben2_name.strip())
        _set_widget(page, "EnjoyerPID2",       data.get("beneficiary_2_id", ""))
        _set_widget(page, "EnjoyerBirthDate2", data.get("beneficiary_2_birth_date", ""))
        _set_widget(page, "EnjoyerAdress2",    data.get("beneficiary_2_address", ""))

    # PEP — האם איש ציבור
    is_pep = str(data.get("is_public_figure", "לא")).lower() in ("כן", "yes", "true", "1")
    pep_widgets = [w for w in page.widgets() if w.field_name == "EnjoyerPublicFigure"]
    for i, w in enumerate(pep_widgets):
        w.field_value = is_pep if i == 0 else (not is_pep)
        w.update()

    # אין נהנים נוספים שפרטיהם לא ידועים
    assoc_widgets = [w for w in page.widgets() if w.field_name == "AssociateStatement"]
    for i, w in enumerate(assoc_widgets):
        w.field_value = (i == 1)  # לא = second checkbox
        w.update()

    doc.save(output_path)
    doc.close()
    return output_path


def fill_all_forms(data, agent_profile, output_folder):
    """ממלא את כל 3 הטפסים ושומר בתיקיית הלקוח."""
    filled = []

    forms = [
        ("הצטרפות_כלל.pdf",        fill_hazdamut),
        ("הכר_את_הלקוח.pdf",       fill_kyc),
        ("ב2_הרשאה.pdf",            fill_b2),
        ("FATCA_CRS.pdf",           fill_fatca_crs),
        ("מינוי_מוטבים.pdf",        fill_mutavim),
        ("אמצעי_תשלום_הרשאה.pdf",  fill_tashlum),
        ("שאלון_נהנה_נאמנות.pdf",   fill_nahane),
    ]

    for filename, filler in forms:
        out_path = os.path.join(output_folder, filename)
        try:
            filler(data, agent_profile, out_path)
            filled.append(filename)
            print(f"  ✅ {filename}")
        except Exception as e:
            print(f"  ⚠️  {filename}: {e}")

    return filled
