#!/usr/bin/env python3
"""
Builds the site/ folder that the VRChat world downloads:

  site/avatars.json   the list the world reads (groups + avatar IDs)
  site/index.html     a preview page you can open in a browser to check the list
  site/editor/        the web editor (copied from editor/)

The world shows each avatar on a pedestal, and VRChat draws the avatar's own picture,
so the list only needs IDs and groups. Names are optional captions.

Run it locally with:  python tools/build.py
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

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "avatars.json"
OUT = ROOT / "site"
ON_GITHUB = os.environ.get("GITHUB_ACTIONS") == "true"
ID_RE = re.compile(r"^avtr_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def fail(errors):
    print("\nThe avatar list was NOT published. Fix these in avatars.json:\n")
    for e in errors:
        print("  - " + e)
        if ON_GITHUB:  # shows as a red note on the Actions run
            print(f"::error file=avatars.json::{e}")
    sys.exit(1)


def main():
    try:
        src = json.loads(SOURCE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail([f"avatars.json is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg} "
              "(usually a missing or extra comma, or a missing quote)"])

    entries = src.get("avatars", [])
    if not isinstance(entries, list) or not entries:
        fail(['"avatars" must be a list with at least one avatar'])

    errors, warnings = [], []
    base_order = [str(b).strip() for b in src.get("bases", []) if str(b).strip()]
    seen = {}
    avatars = []
    for i, e in enumerate(entries, start=1):
        if not isinstance(e, dict):
            errors.append(f"avatar #{i} is not an object {{ ... }}")
            continue
        aid = str(e.get("id", "")).strip().lower()
        base = str(e.get("base", "")).strip()
        name = str(e.get("name", "")).strip()
        where = f'avatar #{i}' + (f' ("{name}")' if name else "")
        if not ID_RE.match(aid):
            errors.append(f'{where}: id "{e.get("id", "")}" doesn\'t look like avtr_xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx')
        if not base:
            errors.append(f'{where}: missing "base" (the group it goes in)')
        if aid in seen:
            warnings.append(f"{where}: same id as avatar #{seen[aid]}")
        seen.setdefault(aid, i)
        if base and base not in base_order:
            base_order.append(base)
        avatars.append({"id": aid, "base": base, "name": name, "quest": bool(e.get("quest", True))})

    if errors:
        fail(errors)

    used = {a["base"] for a in avatars}
    empty = [b for b in base_order if b not in used]
    if empty:
        warnings.append("groups with no avatars are hidden: " + ", ".join(empty))
    bases = [b for b in base_order if b in used]
    index = {b: i for i, b in enumerate(bases)}
    descs = src.get("descriptions", {})
    if not isinstance(descs, dict):
        fail(['"descriptions" must look like { "Group name": "text", ... }'])
    for b in descs:
        if b not in index:
            warnings.append(f'description for "{b}" is ignored: no group has that name')

    data = {
        "title": str(src.get("title", "Avatars")),
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "description": str(src.get("description", "")).strip(),
        "bases": bases,
        "descriptions": [str(descs.get(b, "")).strip() for b in bases],
        "avatars": [dict(a, base=index[a["base"]]) for a in avatars],
    }
    # Fingerprint of the list: the world only rebuilds the picker when this changes.
    content = {k: v for k, v in data.items() if k != "updated"}
    data["hash"] = hashlib.sha1(json.dumps(content, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("atlas-*.jpg"):  # left over from the old thumbnail system
        old.unlink()
    (OUT / "avatars.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    write_preview(data)
    if (ROOT / "editor").is_dir():
        shutil.rmtree(OUT / "editor", ignore_errors=True)
        shutil.copytree(ROOT / "editor", OUT / "editor")

    for w in warnings:
        print("warning: " + w)
        if ON_GITHUB:
            print(f"::warning file=avatars.json::{w}")
    print(f"Built {len(avatars)} avatars in {len(bases)} groups.")


def write_preview(data):
    sections = []
    for bi, base in enumerate(data["bases"]):
        rows = [f'<li><a href="https://vrchat.com/home/avatar/{a["id"]}">{html.escape(a["name"]) or a["id"]}</a>'
                f'{" <small>PC only</small>" if not a["quest"] else ""}</li>'
                for a in data["avatars"] if a["base"] == bi]
        desc = data["descriptions"][bi]
        sections.append(f"<h2>{html.escape(base)} <span>{len(rows)}</span></h2>"
                        + (f"<p>{html.escape(desc)}</p>" if desc else "") + f"<ul>{''.join(rows)}</ul>")
    page = f"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{html.escape(data["title"])}</title><style>
body{{margin:0;padding:24px;font:15px system-ui,sans-serif;background:#12141b;color:#e8eaf2}}
h1{{margin:0 0 4px}} h2{{margin:28px 0 8px;font-size:18px}} h2 span,p,small{{color:#8a90a3;font-weight:400}}
a{{color:#19a1f0}} li{{margin:3px 0}}
</style></head><body><h1>{html.escape(data["title"])}</h1>
{f"<p>{html.escape(data['description'])}</p>" if data["description"] else ""}
<p>{len(data["avatars"])} avatars · updated {data["updated"]} · <a href="editor/">Edit the list</a></p>{''.join(sections)}</body></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
