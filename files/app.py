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

from flask import Flask, jsonify, send_from_directory, abort, request, Response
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

# ---- app --------------------------------------------------------------------

app = Flask(__name__, static_folder=None)
ROOT = os.path.dirname(os.path.abspath(__file__))
# DATA_DIR points at the mounted persistent disk in production; falls back to the
# repo folder locally. Everything the admin writes must live here or a redeploy
# wipes it.
DATA_DIR = os.environ.get("DATA_DIR", ROOT)
DATA = os.path.join(DATA_DIR, "models.json")
UPLOADS = os.path.join(DATA_DIR, "uploads")
os.makedirs(UPLOADS, exist_ok=True)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024          # 12 MB per upload
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}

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
BY_ID = {}
def reindex():
    global BY_ID
    BY_ID = {m["id"]: m for m in MODELS}
reindex()

EDITABLE = ("name", "board", "cities", "blurb", "gender", "specs", "work", "headshots")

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
    mid = (data.get("id") or "").strip() or ("model-" + str(len(MODELS) + 1))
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
