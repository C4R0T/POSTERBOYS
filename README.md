# POSTER — Model Management (mockup)

Two mirror-image brands: **POSTERBOYS** (white on black) and **POSTERGIRLS**
(black on white). A split landing chooses a side; the men's board is a
mouse-scrollable roster; the women's board isn't live yet and shows an
"Open to submissions" wall that leads to the Apply form. Models can book
digitals shoots at `/booking`. Models are presented as **PosterBoy N** with their
real name smaller beneath. Flask backend with a persistent store and an admin
editor. Photo frames are intentionally blank, ready for real assets.

## Run
```bash
pip install -r requirements.txt
python app.py
```
- Site:  http://127.0.0.1:5000
- Admin: http://127.0.0.1:5000/admin  (password-protected)

## Public flow
1. **Landing** — hover a side to reveal its scheme. POSTERBOYS enters; POSTERGIRLS
   shows the "Open to submissions" wall, whose button opens Apply with the board
   set to POSTERGIRLS. **Book Digitals** and **Apply Now** links
   sit at the bottom.
2. **Loading** — a 4-wide grid of numbered frames scrolls past, wordmark
   (POSTERBOY / POSTERGIRL) held center, then wipes to the roster.
3. **Roster** — scroll the strip (wheel / drag / ← →). The centred model becomes
   **PosterBoy N** (name smaller) with a 1-main-plus-3 shot layout. Click it or
   "View portfolio" for their page. Header has **Contact**; the top-right link
   crosses to the other board. Esc steps back.
4. **Digitals booking** (`/booking`, or **Book Digitals** on the landing) —
   the same page; it plays the loading montage, then lands on the booking view instead of the
   roster. Calendar → fixed 1-hour slot → solo (£250) or group of 3 (20% off
   each, £600) → details → request. Taken slots disappear for everyone; the
   server re-checks on submit (409 if someone got there first). Prices, slots,
   closed weekdays and the booking window live in `BOOKING` in `app.py`.

## Admin (`/admin`)
The admin route is behind HTTP Basic Auth. Any username works; the password is
`POSTERBOYX` (set as `ADMIN_PASSWORD` in `app.py`). The same password guards the
`PUT` / `POST` / `DELETE` API routes; public `GET` routes stay open.

- Lists the whole roster; click a model to edit, or **+ New model**.
- Edit name, gender, board, cities, blurb, measurements (add/remove rows),
  work (client / kind / year / shape + image), and **photos**: the 4 headshots
  (1 main + 3) shown in the intro. **Save**, **Delete**, or **Create**.
- **Booking page photos**: add, reorder and remove the example pictures shown on
  `/booking`. Large photos are shrunk to 2000px in the browser before upload.
- Uploading an image (headshot or work) posts it to `/api/upload`, which stores
  it under `uploads/` and returns a URL saved on the model. Those images then
  appear on the public site (roster, intro, portfolio, and the loading grid).
  Offline (the preview file), uploads fall back to in-browser data URLs.
- Writes go to the API and persist to `models.json` (created on first run).
- Opened without the server (e.g. the preview file), the admin still renders and
  edits stay in memory for the session, flagged "offline".

## API
- `GET  /api/models` · `GET /api/models?gender=m|f` · `GET /api/models/<id>`
- `PUT  /api/models/<id>`  update   ·  `POST /api/models` create  ·  `DELETE /api/models/<id>`
- `POST /api/upload` (auth) store an image  ·  `GET /uploads/<file>` serve it
- `GET  /api/booking` prices, slots and taken slots (no personal data)  ·
  `POST /api/booking` request a slot
- `GET  /api/bookings` (auth) all bookings  ·  `DELETE /api/bookings/<id>` (auth) cancel

## Photos
Frames fill from each model's images: `headshots` (main + 3) drive the intro,
roster thumbnails, and the loading grid; each work item's `image` drives the
portfolio grid. Add or replace them in `/admin`. Frames stay blank until an image
is set.

## Files
- `app.py` — backend, generator, persistent store, admin API
- `index.html` / `admin.html` — generated (data baked in as an offline fallback)
- `index_template.html` / `admin_template.html` — sources (`__SEED__` placeholder);
  `index.template.html` / `admin.template.html` are identical copies
- `models.json` — created on first run; the editable source of truth
- `uploads/` — created on first upload; stores uploaded images
- `applications.json` / `bookings.json` — created on first apply / booking;
  personal data, git-ignored
