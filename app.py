"""
FIGURE — Model Management (mockup backend)

Run:
    pip install -r requirements.txt
    python app.py
    open http://127.0.0.1:5000

Endpoints:
    GET /                 -> the site (index.html)
    GET /api/models       -> all 30 models
    GET /api/models/<id>  -> one model
"""

from flask import Flask, jsonify, send_from_directory, abort, request, Response, redirect
import os
import uuid
from functools import wraps

# ---- deterministic pseudo-random helpers (mirrored so data is stable) ----

def _h(s):
    acc = 0
    for ch in s:
        acc = (acc * 31 + ord(ch)) % 2147483647
    return acc

def pick(s, arr):
    return arr[_h(s) % len(arr)]

def rng(s, lo, hi):
    return lo + _h(s) % (hi - lo + 1)

# ---- source lists -----------------------------------------------------------

FEMALE = [
    ("ines", "Ines Kovač"), ("naomi", "Naomi True"), ("kaya", "Kaya Renn"),
    ("mara", "Mara Devlin"), ("suki", "Suki Amara"), ("lian", "Lian Frost"),
    ("noor", "Noor Halim"), ("priya", "Priya Venn"), ("elodie", "Elodie March"),
    ("rania", "Rania Sol"),
]
MALE = [
    ("theo", "Theo Alland"), ("elias", "Elias Vint"), ("jonas", "Jonas Pike"),
    ("andre", "Andre Lund"), ("marco", "Marco Reyes"), ("kaito", "Kaito Mori"),
    ("sami", "Sami Or"), ("dane", "Dane Wolfe"), ("ravi", "Ravi Sen"),
    ("lucas", "Lucas Brandt"), ("otis", "Otis Vale"), ("emeka", "Emeka Obi"),
    ("finn", "Finn Harlow"), ("iker", "Iker Solano"), ("nikolai", "Nikolai Brandt"),
    ("tomas", "Tomas Reit"), ("zayd", "Zayd Amin"), ("bo", "Bo Hartley"),
    ("cyrus", "Cyrus Dane"), ("matteo", "Matteo Ferro"),
]

# roster order — women interleaved through the first stretch, then the rest
ORDER = [
    "theo", "ines", "jonas", "naomi", "elias", "kaya", "marco", "mara",
    "kaito", "suki", "sami", "lian", "dane", "noor", "ravi", "priya",
    "lucas", "elodie", "otis", "rania", "emeka", "finn", "iker", "nikolai",
    "tomas", "zayd", "bo", "cyrus", "matteo", "andre",
]

CITIES = ["London", "Paris", "Milan", "New York", "Berlin", "Copenhagen", "Tokyo"]
HAIR = ["Dark brown", "Brown", "Black", "Auburn", "Platinum", "Blonde", "Light brown"]
EYES = ["Green", "Brown", "Blue", "Grey", "Hazel"]
CLIENTS = ["Maison Vael", "AIGRETTE", "KENGO", "Objet", "PALL MALL",
           "Sable & Cole", "LOOMSTATE", "Vernier Paris", "STILL Magazine", "PERIOD."]
KINDS = ["Campaign", "Editorial", "Runway", "Lookbook", "Cover", "Beauty", "Lifestyle", "Test"]
YEARS = ["2025", "2024", "2023", "2022"]
SHAPES = ["tall", "wide", "sq"]

BLURB_F = [
    "Editorial and runway with a still, sculptural presence the camera settles into.",
    "A beauty and campaign face whose warmth reads at any distance.",
    "Commercial and lifestyle — an easy, believable warmth brands book again and again.",
]
BLURB_M = [
    "Tailoring and editorial; a classic line with a modern, unfussy manner.",
    "Campaign and runway with a grounded, athletic presence and quiet gravity.",
    "Strong, graphic features and a fearless way with unconventional casting.",
]

# ---- generation -------------------------------------------------------------

def _imperial(cm):
    inches = int(cm / 2.54 + 0.5)
    return f"{cm} / {inches // 12}\u2032{inches % 12}\u2033"

def _cities(mid):
    a = pick(mid + "c1", CITIES)
    if _h(mid + "c2") % 5 < 3:  # ~60% have a second city
        rest = [c for c in CITIES if c != a]
        b = pick(mid + "c2b", rest)
        return f"{a} \u00b7 {b}"
    return a

def _specs(mid, gender):
    hair = pick(mid + "hair", HAIR)
    eyes = pick(mid + "eyes", EYES)
    ht = _imperial(rng(mid + "ht", 172, 181) if gender == "f" else rng(mid + "ht", 183, 193))
    if gender == "f":
        return {
            "Height": ht,
            "Bust": str(rng(mid + "b", 79, 87)),
            "Waist": str(rng(mid + "w", 58, 65)),
            "Hips": str(rng(mid + "hp", 86, 93)),
            "Shoe": str(rng(mid + "s", 38, 41)),
            "Hair": hair,
            "Eyes": eyes,
        }
    return {
        "Height": ht,
        "Chest": str(rng(mid + "ch", 96, 102)),
        "Waist": str(rng(mid + "w", 77, 83)),
        "Suit": f"{rng(mid + 'su', 38, 42)}{pick(mid + 'sl', ['R', 'L'])}",
        "Shoe": str(rng(mid + "s", 43, 46)),
        "Hair": hair,
        "Eyes": eyes,
    }

def _work(mid):
    n = 4 + _h(mid + "wn") % 4  # 4..7 pieces
    start = _h(mid) % 3
    out = []
    for k in range(n):
        out.append({
            "client": pick(mid + "cl" + str(k), CLIENTS),
            "kind": pick(mid + "kd" + str(k), KINDS),
            "year": pick(mid + "yr" + str(k), YEARS),
            "shape": SHAPES[(k + start) % 3],
        })
    return out

def _board(mid, gender):
    label = "Women" if gender == "f" else "Men"
    sub = "New Faces" if _h(mid + "bd") % 4 == 0 else "Main"
    return f"{label} \u2014 {sub}"

def generate_models():
    meta = {}
    for mid, name in FEMALE:
        meta[mid] = (name, "f")
    for mid, name in MALE:
        meta[mid] = (name, "m")

    models = []
    for mid in ORDER:
        name, gender = meta[mid]
        models.append({
            "id": mid,
            "name": name,
            "gender": gender,
            "board": _board(mid, gender),
            "cities": _cities(mid),
            "blurb": pick(mid + "bl", BLURB_F if gender == "f" else BLURB_M),
            "specs": _specs(mid, gender),
            "work": _work(mid),
        })
    return models

import json
import datetime
import smtplib
import threading
from email.message import EmailMessage

# ---- app --------------------------------------------------------------------

app = Flask(__name__, static_folder=None)
ROOT = os.path.dirname(os.path.abspath(__file__))
# DATA_DIR points at the mounted persistent disk in production; falls back to the
# repo folder locally. Everything the admin writes must live here or a redeploy
# wipes it.
DATA_DIR = os.environ.get("DATA_DIR", ROOT)
DATA = os.path.join(DATA_DIR, "models.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
APPS_FILE = os.path.join(DATA_DIR, "applications.json")
UPLOADS = os.path.join(DATA_DIR, "uploads")
os.makedirs(UPLOADS, exist_ok=True)
# No upload size cap. Note: your host may still enforce its own request limit,
# and very large files fill the disk and slow the site for visitors.
app.config["MAX_CONTENT_LENGTH"] = None
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}
APPLY_EXT = ALLOWED_EXT | {"pdf", "heic"}

# ---- site settings (editable in admin) --------------------------------------

CONTACT_EMAIL = "contact@posterboycasting.uk"   # the only address we use
OLD_DOMAIN = "@posterboyagency.com"               # these mailboxes no longer exist

def current_email(addr):
    """Swap an address on the old domain for the one that still works."""
    addr = addr or ""
    return CONTACT_EMAIL if addr.strip().lower().endswith(OLD_DOMAIN) else addr

DEFAULT_SETTINGS = {
    "notifyEmail": CONTACT_EMAIL,             # where new applications are emailed
    "office": "66 Paul Street, London EC2A 4NA",
    "heightRequirement": "Minimum height 5'11\" (180cm)",
    "heightRequirementGirls": "",             # shown on POSTERGIRLS applications; blank hides it
    "bookingNotifyEmail": CONTACT_EMAIL,      # where new digitals bookings are emailed
    "bookingPhotos": [],                      # example pictures on /booking, in display order
    "applyIntro": "We review every application. Send recent, unedited photographs \u2014 a headshot and a full-length shot are enough to start.",
    "emails": [
        {"label": "General enquiry", "address": CONTACT_EMAIL},
    ],
}

def save_settings(s):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                stored = json.load(f)
            merged = dict(DEFAULT_SETTINGS)
            merged.update(stored)
            # settings saved before the old mailboxes were removed
            for k in ("notifyEmail", "bookingNotifyEmail"):
                merged[k] = current_email(merged.get(k))
            merged["emails"] = [dict(e, address=current_email(e.get("address")))
                                for e in merged.get("emails") or [] if isinstance(e, dict)]
            return merged
        except Exception:
            pass
    save_settings(DEFAULT_SETTINGS)
    return dict(DEFAULT_SETTINGS)

SETTINGS = load_settings()

# ---- persistent store (so admin edits survive restarts) ---------------------

def save_store(models):
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(models, f, ensure_ascii=False, indent=2)

def load_store():
    if os.path.exists(DATA):
        try:
            with open(DATA, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    models = generate_models()
    save_store(models)
    return models

MODELS = load_store()

# fill in the booking address for models saved without one, or with an old mailbox
_changed = False
for _m in MODELS:
    _email = current_email(_m.get("email")) or CONTACT_EMAIL
    if _email != _m.get("email"):
        _m["email"] = _email
        _changed = True
if _changed:
    save_store(MODELS)

BY_ID = {}
def reindex():
    global BY_ID
    BY_ID = {m["id"]: m for m in MODELS}
reindex()

EDITABLE = ("name", "board", "cities", "blurb", "gender", "specs", "work", "headshots", "email")

# ---- admin auth -------------------------------------------------------------

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "POSTERBOYX")   # set ADMIN_PASSWORD in production

def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.authorization
        if not auth or auth.password != ADMIN_PASSWORD:
            return Response(
                "Authentication required.", 401,
                {"WWW-Authenticate": 'Basic realm="POSTER Admin"'},
            )
        return f(*args, **kwargs)
    return wrapper

# ---- public routes ----------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(ROOT, "index.html")

# /booking is the same page; the page sees the path, plays the opening and
# lands on the digitals booking view instead of the roster.
@app.route("/booking")
def booking_page():
    return send_from_directory(ROOT, "index.html")

@app.route("/booking/")
def booking_slash():
    return redirect("/booking", code=301)

@app.route("/admin")
@require_auth
def admin():
    return send_from_directory(ROOT, "admin.html")

@app.route("/api/models")
def api_models():
    g = request.args.get("gender")
    if g in ("m", "f"):
        return jsonify([m for m in MODELS if m["gender"] == g])
    return jsonify(MODELS)

@app.route("/api/models/<mid>")
def api_model(mid):
    m = BY_ID.get(mid)
    if not m:
        abort(404)
    return jsonify(m)

# ---- diagnostics ------------------------------------------------------------

@app.route("/api/health")
@require_auth
def api_health():
    """Tells you whether saving can actually work on this deployment."""
    writable = False
    try:
        probe = os.path.join(DATA_DIR, ".write-test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        writable = True
    except Exception:
        pass

    exists = os.path.exists(DATA)
    modified = size = None
    if exists:
        st = os.stat(DATA)
        size = st.st_size
        modified = datetime.datetime.fromtimestamp(
            st.st_mtime, datetime.timezone.utc
        ).isoformat(timespec="seconds")

    try:
        uploads_count = len(os.listdir(UPLOADS))
    except Exception:
        uploads_count = 0

    return jsonify({
        "data_dir": DATA_DIR,
        "writable": writable,
        # a mounted Render disk lives outside the code folder; if DATA_DIR is the
        # repo folder, the filesystem is ephemeral and resets on every deploy
        "persistent": os.path.abspath(DATA_DIR) != os.path.abspath(ROOT),
        "models_file_exists": exists,
        "models_file_size": size,
        "models_file_modified": modified,
        "models_in_memory": len(MODELS),
        "uploads_count": uploads_count,
        "pid": os.getpid(),
        "email_configured": mail_configured(),
    })

# ---- settings ---------------------------------------------------------------

@app.route("/api/settings")
def api_settings():
    return jsonify(SETTINGS)

@app.route("/api/settings", methods=["PUT"])
@require_auth
def api_settings_update():
    data = request.get_json(force=True, silent=True) or {}
    for k in ("office", "heightRequirement", "heightRequirementGirls", "applyIntro",
              "emails", "notifyEmail", "bookingNotifyEmail"):
        if k in data:
            SETTINGS[k] = data[k]
    if isinstance(data.get("bookingPhotos"), list):
        SETTINGS["bookingPhotos"] = [u for u in data["bookingPhotos"]
                                     if isinstance(u, str) and u.startswith("/uploads/")]
    save_settings(SETTINGS)
    return jsonify(SETTINGS)

# ---- email notifications ----------------------------------------------------
# Configure with environment variables; if they're absent, applications are still
# saved and the site behaves normally - only the email is skipped.
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_FROM = os.environ.get("SMTP_FROM", SMTP_USER)

def mail_configured():
    return bool(SMTP_HOST and SMTP_USER and SMTP_PASS)

def _send(to_addr, subject, body, reply_to=None):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = SMTP_FROM or SMTP_USER
    msg["To"] = to_addr
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)
    if SMTP_PORT == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=20) as s:
            s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as s:
            s.ehlo()
            if s.has_extn("starttls"):        # most providers on 587; skip if unsupported
                s.starttls()
                s.ehlo()
            if SMTP_USER and SMTP_PASS and s.has_extn("auth"):
                s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg)

def notify_application(item, base_url):
    """Emailed in a background thread so the applicant never waits on SMTP."""
    if not mail_configured():
        return
    to_addr = SETTINGS.get("notifyEmail") or CONTACT_EMAIL
    files = "\n".join(base_url.rstrip("/") + f["url"] for f in item.get("files", [])) or "(none attached)"
    body = (
        f"New application - {item['name']}\n\n"
        f"Board:     {item.get('board') or '-'}\n"
        f"Email:     {item['email']}\n"
        f"Height:    {item.get('height') or '-'}\n"
        f"Location:  {item.get('location') or '-'}\n"
        f"Instagram: {item.get('instagram') or '-'}\n"
        f"Received:  {item.get('received')}\n\n"
        f"Message:\n{item.get('message') or '(none)'}\n\n"
        f"Photos:\n{files}\n"
    )
    try:
        board = f" ({item['board']})" if item.get("board") else ""
        _send(to_addr, f"New application{board} - {item['name']}", body, reply_to=item["email"])
    except Exception as exc:                      # never break the form over email
        app.logger.warning("application email failed: %s", exc)

# ---- applications (from the public Apply form) ------------------------------

def load_apps():
    if os.path.exists(APPS_FILE):
        try:
            with open(APPS_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_apps(items):
    with open(APPS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

@app.route("/api/apply", methods=["POST"])
def api_apply():
    form = request.form
    name = (form.get("name") or "").strip()
    email = (form.get("email") or "").strip()
    if not name or not email:
        abort(400)
    board = (form.get("board") or "").strip().upper()
    if board not in ("POSTERBOYS", "POSTERGIRLS"):
        board = "POSTERBOYS"

    saved = []
    for f in request.files.getlist("photos"):
        if not f or not f.filename:
            continue
        ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
        if ext not in APPLY_EXT:
            continue
        fname = uuid.uuid4().hex + "." + ext
        f.save(os.path.join(UPLOADS, fname))
        saved.append({"url": "/uploads/" + fname, "name": f.filename})

    item = {
        "id": uuid.uuid4().hex[:12],
        "received": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "board": board,
        "name": name,
        "email": email,
        "height": (form.get("height") or "").strip(),
        "location": (form.get("location") or "").strip(),
        "instagram": (form.get("instagram") or "").strip(),
        "message": (form.get("message") or "").strip(),
        "files": saved,
    }
    items = load_apps()
    items.insert(0, item)
    save_apps(items)

    threading.Thread(
        target=notify_application, args=(item, request.url_root), daemon=True
    ).start()

    return jsonify({"ok": True, "id": item["id"], "files": len(saved),
                    "notified": mail_configured()}), 201

@app.route("/api/test-email", methods=["POST"])
@require_auth
def api_test_email():
    if not mail_configured():
        return jsonify({"ok": False, "error": "SMTP is not configured on the server "
                                              "(set SMTP_HOST, SMTP_USER, SMTP_PASS)."}), 400
    to_addr = SETTINGS.get("notifyEmail") or CONTACT_EMAIL
    try:
        _send(to_addr, "POSTER - test email", "This is a test. Application notifications are working.")
        return jsonify({"ok": True, "sent_to": to_addr})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500

@app.route("/api/applications")
@require_auth
def api_applications():
    return jsonify(load_apps())

@app.route("/api/applications/<aid>", methods=["DELETE"])
@require_auth
def api_application_delete(aid):
    items = [a for a in load_apps() if a.get("id") != aid]
    save_apps(items)
    return jsonify({"deleted": aid})

# ---- digitals booking (public /booking page) --------------------------------
# Change prices, slots and opening days here. The booking page reads all of this
# from /api/booking, so nothing else needs editing.
BOOKING = {
    "price": 250,              # GBP per model for one slot (one hour)
    "currency": "GBP",
    "groupSize": 3,            # a group booking is exactly this many models...
    "groupDiscount": 0.20,     # ...and each of them gets this much off (0.20 = 20%)
    "slots": ["10:00", "11:00", "12:00", "14:00", "15:00", "16:00"],   # 1-hour slots, start times
    "closedWeekdays": [5, 6],  # Monday=0 ... Sunday=6 (Sat + Sun closed)
    "horizonDays": 90,         # how far ahead a model can book
}
BOOKINGS_FILE = os.path.join(DATA_DIR, "bookings.json")
BOOK_LOCK = threading.Lock()   # two people grabbing the same slot at once

try:
    from zoneinfo import ZoneInfo
    LONDON = ZoneInfo("Europe/London")
except Exception:              # no tz database (bare Windows): fall back to server time
    LONDON = None

def london_now():
    return datetime.datetime.now(LONDON) if LONDON else datetime.datetime.now()

def _money(x):
    x = round(x, 2)
    return int(x) if float(x).is_integer() else x

def booking_quote(party):
    """Price for one slot. A group is groupSize models, each discounted."""
    group = party == "group"
    models = BOOKING["groupSize"] if group else 1
    subtotal = BOOKING["price"] * models
    discount = subtotal * BOOKING["groupDiscount"] if group else 0
    return {
        "models": models,
        "subtotal": _money(subtotal),
        "discount": _money(discount),
        "total": _money(subtotal - discount),
        "perModel": _money((subtotal - discount) / models),
    }

def slot_end(t):
    h, m = (int(x) for x in t.split(":"))
    return f"{(h + 1) % 24:02d}:{m:02d}"

def load_bookings():
    if os.path.exists(BOOKINGS_FILE):
        try:
            with open(BOOKINGS_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_bookings(items):
    with open(BOOKINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def notify_booking(b):
    if not mail_configured():
        return
    to_addr = SETTINGS.get("bookingNotifyEmail") or CONTACT_EMAIL
    party = "Solo" if b["party"] == "solo" else f"Group of {b['models']}"
    others = "".join(f"\n  - {g['name']}{(' <' + g['email'] + '>') if g.get('email') else ''}"
                     for g in b.get("group", []))
    body = (
        f"New digitals booking - {b['name']}\n\n"
        f"When:      {b['date']}  {b['time']}-{b['end']}\n"
        f"Booking:   {party}{others}\n"
        f"Total:     £{b['total']}" + (f"  (£{b['discount']} group discount)" if b["discount"] else "") + "\n\n"
        f"Email:     {b['email']}\n"
        f"Phone:     {b.get('phone') or '-'}\n"
        f"Instagram: {b.get('instagram') or '-'}\n"
        f"Received:  {b['received']}\n\n"
        f"Notes:\n{b.get('notes') or '(none)'}\n"
    )
    try:
        _send(to_addr, f"Digitals booking - {b['date']} {b['time']} - {b['name']}", body,
              reply_to=b["email"])
    except Exception as exc:
        app.logger.warning("booking email failed: %s", exc)

@app.route("/api/booking")
def api_booking_info():
    """Prices, slots and which slots are already taken. No personal details."""
    now = london_now()
    today = now.date().isoformat()
    taken = {}
    for b in load_bookings():
        if b.get("date", "") >= today:
            taken.setdefault(b["date"], []).append(b["time"])
    return jsonify(dict(BOOKING, today=today, now=now.strftime("%H:%M"), taken=taken,
                        photos=SETTINGS.get("bookingPhotos") or []))

@app.route("/api/booking", methods=["POST"])
def api_booking_create():
    data = request.get_json(force=True, silent=True) or {}
    clean = lambda k, n=200: str(data.get(k) or "").strip()[:n]
    name, email = clean("name"), clean("email")
    date_s, time_s = clean("date", 10), clean("time", 5)
    party = "group" if data.get("party") == "group" else "solo"

    def bad(msg, code=400):
        return jsonify({"ok": False, "error": msg}), code

    if not name or "@" not in email:
        return bad("Please add your name and a valid email.")
    try:
        day = datetime.date.fromisoformat(date_s)
    except ValueError:
        return bad("Pick a date.")
    if time_s not in BOOKING["slots"]:
        return bad("Pick one of the listed times.")

    group = []
    if party == "group":
        for g in (data.get("group") or [])[:BOOKING["groupSize"] - 1]:
            gn = str((g or {}).get("name") or "").strip()[:200]
            ge = str((g or {}).get("email") or "").strip()[:200]
            if gn:
                group.append({"name": gn, "email": ge})
        if len(group) != BOOKING["groupSize"] - 1:
            return bad(f"Add the names of the other {BOOKING['groupSize'] - 1} models in your group.")

    now = london_now()
    today = now.date()
    if day < today or day > today + datetime.timedelta(days=BOOKING["horizonDays"]):
        return bad("That date can't be booked.")
    if day.weekday() in BOOKING["closedWeekdays"]:
        return bad("We don't shoot on that day.")
    if day == today and time_s <= now.strftime("%H:%M"):
        return bad("That time has already passed.")

    q = booking_quote(party)
    item = {
        "id": uuid.uuid4().hex[:12],
        "received": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "date": day.isoformat(),
        "time": time_s,
        "end": slot_end(time_s),
        "party": party,
        "models": q["models"],
        "name": name,
        "email": email,
        "phone": clean("phone", 40),
        "instagram": clean("instagram", 60),
        "group": group,
        "notes": clean("notes", 2000),
        "currency": BOOKING["currency"],
        "subtotal": q["subtotal"],
        "discount": q["discount"],
        "total": q["total"],
    }
    with BOOK_LOCK:
        items = load_bookings()
        if any(b.get("date") == item["date"] and b.get("time") == time_s for b in items):
            return bad("Sorry, that slot was just booked. Please pick another time.", 409)
        items.append(item)
        save_bookings(items)

    threading.Thread(target=notify_booking, args=(item,), daemon=True).start()
    return jsonify({"ok": True, "booking": item, "notified": mail_configured()}), 201

@app.route("/api/bookings")
@require_auth
def api_bookings():
    return jsonify(sorted(load_bookings(), key=lambda b: (b.get("date", ""), b.get("time", ""))))

@app.route("/api/bookings/<bid>", methods=["DELETE"])
@require_auth
def api_booking_delete(bid):
    with BOOK_LOCK:
        save_bookings([b for b in load_bookings() if b.get("id") != bid])
    return jsonify({"deleted": bid})

# ---- images -----------------------------------------------------------------

@app.route("/uploads/<path:name>")
def uploaded(name):
    return send_from_directory(UPLOADS, name)

@app.route("/api/upload", methods=["POST"])
@require_auth
def api_upload():
    f = request.files.get("file")
    if not f or not f.filename:
        abort(400)
    ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    if ext not in ALLOWED_EXT:
        abort(400)
    name = uuid.uuid4().hex + "." + ext
    f.save(os.path.join(UPLOADS, name))
    return jsonify({"url": "/uploads/" + name})

# ---- admin write routes -----------------------------------------------------

@app.route("/api/models/<mid>", methods=["PUT"])
@require_auth
def api_update(mid):
    m = BY_ID.get(mid)
    if not m:
        abort(404)
    data = request.get_json(force=True, silent=True) or {}
    for k in EDITABLE:
        if k in data:
            m[k] = data[k]
    save_store(MODELS)
    return jsonify(m)

@app.route("/api/models", methods=["POST"])
@require_auth
def api_create():
    data = request.get_json(force=True, silent=True) or {}
    mid = (data.get("id") or "").strip()
    if not mid:
        # count up from the roster size: after a delete, that number can still be in use
        n = len(MODELS) + 1
        while f"model-{n}" in BY_ID:
            n += 1
        mid = f"model-{n}"
    if BY_ID.get(mid):
        abort(409)
    model = {
        "id": mid,
        "name": data.get("name", "New Model"),
        "gender": data.get("gender", "m"),
        "board": data.get("board", "Men \u2014 Main"),
        "cities": data.get("cities", "London"),
        "blurb": data.get("blurb", ""),
        "specs": data.get("specs", {}),
        "work": data.get("work", []),
        "headshots": data.get("headshots", []),
        "email": data.get("email") or CONTACT_EMAIL,
    }
    MODELS.append(model)
    reindex()
    save_store(MODELS)
    return jsonify(model), 201

@app.route("/api/models/<mid>", methods=["DELETE"])
@require_auth
def api_delete(mid):
    global MODELS
    if not BY_ID.get(mid):
        abort(404)
    MODELS = [m for m in MODELS if m["id"] != mid]
    reindex()
    save_store(MODELS)
    return jsonify({"deleted": mid})

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "dump":
        import json
        print(json.dumps(generate_models()))
    else:
        app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
