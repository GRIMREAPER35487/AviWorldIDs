#!/usr/bin/env python3
"""
Builds the site/ folder that the VRChat world downloads:

  site/avatars.json   the list, with each avatar's thumbnail position
  site/atlas-N.jpg    thumbnails packed 8 x 10 per image (VRChat loads one image every 5 s,
                      so packing them means 80 thumbnails arrive in one download)
  site/index.html     a preview page you can open in a browser to check the list
  site/editor/        the web editor (copied from editor/)

Run it locally with:  pip install pillow  then  python tools/build.py
The GitHub Action runs it on every push and publishes site/ to GitHub Pages.
"""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "avatars.json"
THUMBS = ROOT / "thumbs"
OUT = ROOT / "site"

COLS, ROWS = 8, 10            # cells per atlas page (must match nothing in Unity; it's sent in the JSON)
CELL_W, CELL_H = 256, 192     # 4:3, like VRChat's own avatar thumbnails
PER_PAGE = COLS * ROWS
MAX_PAGES = 16                # the world needs at least this many atlas URLs (Tools > Avi Picker)
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
ON_GITHUB = os.environ.get("GITHUB_ACTIONS") == "true"
ID_RE = re.compile(r"^avtr_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def fail(errors):
    print("\nThe avatar list was NOT published. Fix these in avatars.json:\n")
    for e in errors:
        print("  - " + e)
        if ON_GITHUB:  # shows as a red note on the Actions run
            print(f"::error file=avatars.json::{e}")
    sys.exit(1)


def find_thumb(entry):
    name = entry.get("image")
    if name:
        p = THUMBS / name
        return p if p.is_file() else None
    for ext in IMAGE_EXTS:  # no "image" given: look for thumbs/<avatar id>.png etc.
        p = THUMBS / (entry["id"] + ext)
        if p.is_file():
            return p
    return None


def main():
    try:
        src = json.loads(SOURCE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail([f"avatars.json is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg} "
              "(usually a missing or extra comma, or a missing quote)"])

    errors, warnings = [], []
    entries = src.get("avatars", [])
    if not isinstance(entries, list) or not entries:
        fail(['"avatars" must be a list with at least one avatar'])

    # Bases: listed order first, then any new ones in the order they appear.
    base_order = [str(b).strip() for b in src.get("bases", []) if str(b).strip()]
    seen_ids = {}
    avatars = []
    no_thumb = []
    for i, e in enumerate(entries, start=1):
        where = f'avatar #{i} ("{e.get("name", "?")}")' if isinstance(e, dict) else f"avatar #{i}"
        if not isinstance(e, dict):
            errors.append(f"{where} is not an object {{ ... }}")
            continue
        aid = str(e.get("id", "")).strip().lower()
        name = str(e.get("name", "")).strip()
        base = str(e.get("base", "")).strip()
        if not ID_RE.match(aid):
            errors.append(f'{where}: id "{e.get("id", "")}" doesn\'t look like avtr_xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx')
        if not name:
            errors.append(f"{where}: missing \"name\"")
        if not base:
            errors.append(f"{where}: missing \"base\"")
        if aid in seen_ids:
            warnings.append(f"{where}: same id as avatar #{seen_ids[aid]}")
        seen_ids.setdefault(aid, i)
        if base and base not in base_order:
            base_order.append(base)
        e = dict(e, id=aid, name=name, base=base)
        thumb = find_thumb(e)
        if thumb is None:
            no_thumb.append(f'{e["name"]} (thumbs/{e["image"]})' if e.get("image") else e["name"])
        avatars.append((e, thumb))

    if errors:
        fail(errors)
    if no_thumb:
        warnings.append(f"{len(no_thumb)} avatar(s) have no thumbnail yet: " + ", ".join(no_thumb[:20])
                        + (" ..." if len(no_thumb) > 20 else ""))

    used = {e["base"] for e, _ in avatars}
    empty = [b for b in base_order if b not in used]
    if empty:
        warnings.append("bases with no avatars are hidden: " + ", ".join(empty))
    bases = [b for b in base_order if b in used]
    base_index = {b: i for i, b in enumerate(bases)}

    pages = (len(avatars) + PER_PAGE - 1) // PER_PAGE
    if pages > MAX_PAGES:
        fail([f"{len(avatars)} avatars need {pages} thumbnail pages; the limit is {MAX_PAGES} ({MAX_PAGES * PER_PAGE} avatars)"])

    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("atlas-*.jpg"):
        old.unlink()

    out_avatars = []
    atlas = None
    for n, (e, thumb) in enumerate(avatars):
        page, cell = divmod(n, PER_PAGE)
        if cell == 0:
            if atlas is not None:
                atlas.save(OUT / f"atlas-{page - 1}.jpg", quality=88, optimize=True)
            atlas = Image.new("RGB", (COLS * CELL_W, ROWS * CELL_H), (24, 26, 34))
        if thumb is not None:
            try:
                with Image.open(thumb) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im = ImageOps.fit(im, (CELL_W, CELL_H), Image.LANCZOS)
                    atlas.paste(im, ((cell % COLS) * CELL_W, (cell // COLS) * CELL_H))
            except Exception as ex:  # a broken image shouldn't block the whole list
                warnings.append(f'{e["name"]}: couldn\'t read {thumb.name} ({ex})')
        out_avatars.append({
            "name": e["name"],
            "base": base_index[e["base"]],
            "id": e["id"],
            "author": str(e.get("author", "")).strip(),
            "quest": bool(e.get("quest", True)),
            "page": page,
            "cell": cell,
        })
    atlas.save(OUT / f"atlas-{pages - 1}.jpg", quality=88, optimize=True)

    data = {
        "title": str(src.get("title", "Avatars")),
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "atlas": {"cols": COLS, "rows": ROWS, "pages": pages},
        "bases": bases,
        "avatars": out_avatars,
    }
    # Fingerprint of the list and every thumbnail page. The world only rebuilds the picker
    # when this changes, so an auto-refresh with nothing new is invisible to players.
    h = hashlib.sha1()
    h.update(json.dumps({k: v for k, v in data.items() if k != "updated"}, sort_keys=True).encode("utf-8"))
    for p in range(pages):
        h.update((OUT / f"atlas-{p}.jpg").read_bytes())
    data["hash"] = h.hexdigest()[:16]
    (OUT / "avatars.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    write_preview(data)
    if (ROOT / "editor").is_dir():
        shutil.rmtree(OUT / "editor", ignore_errors=True)
        shutil.copytree(ROOT / "editor", OUT / "editor")

    for w in warnings:
        print("warning: " + w)
        if ON_GITHUB:
            print(f"::warning file=avatars.json::{w}")
    print(f"Built {len(out_avatars)} avatars in {len(bases)} bases, {pages} thumbnail page(s).")


def write_preview(data):
    cols, rows = data["atlas"]["cols"], data["atlas"]["rows"]
    sections = []
    for bi, base in enumerate(data["bases"]):
        cards = []
        for a in data["avatars"]:
            if a["base"] != bi:
                continue
            x = (a["cell"] % cols) * 100 / (cols - 1)
            y = (a["cell"] // cols) * 100 / (rows - 1)
            cards.append(
                f'<div class="card"><div class="thumb" style="background-image:url(atlas-{a["page"]}.jpg);'
                f'background-position:{x:.4f}% {y:.4f}%"></div>'
                f'<b>{html.escape(a["name"])}</b><small>{html.escape(a["author"])}'
                f'{" · PC only" if not a["quest"] else ""}</small><code>{a["id"]}</code></div>')
        sections.append(f"<h2>{html.escape(base)} <span>{len(cards)}</span></h2><div class=grid>{''.join(cards)}</div>")
    page = f"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{html.escape(data["title"])}</title><style>
body{{margin:0;padding:24px;font:15px system-ui,sans-serif;background:#12141b;color:#e8eaf2}}
h1{{margin:0 0 4px}} h2{{margin:28px 0 12px;font-size:18px}} h2 span,p{{color:#8a90a3;font-weight:400}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}}
.card{{background:#1d2029;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:4px}}
.thumb{{aspect-ratio:4/3;border-radius:6px;background-size:{cols * 100}% {rows * 100}%;background-color:#262a36}}
small{{color:#8a90a3}} code{{font-size:11px;color:#5d6377;word-break:break-all}}
</style></head><body><h1>{html.escape(data["title"])}</h1>
<p>{len(data["avatars"])} avatars · updated {data["updated"]} · <a href="editor/" style="color:#19a1f0">Edit the list</a></p>{''.join(sections)}</body></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
