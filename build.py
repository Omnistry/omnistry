"""Builds the Omnistry site into _site/.

Dutch lives at /, English at /en/. Notes come from content/notes/*.md
(written by hand or through the CMS at /admin/).

Run locally:  pip install markdown pyyaml  &&  python build.py
"""
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = "https://omnistry.nl"
LANGS = ("nl", "en")

T = {
    "nl": {
        "home_title": "Omnistry · Kleine software voor de momenten tussen mensen",
        "home_desc": "Omnistry bouwt kleine tools voor dingen die onnodig lastig zijn. Thuisbasis van writehe.re en whosthe.re.",
        "notes_title": "Notes · Omnistry",
        "notes_desc": "Notes van Omnistry over design, bouwen en kleine tools.",
        "notes_h1": "Alle <em>notes.</em>",
        "notes_empty": "De eerste note komt eraan.",
        "back": "← Alle notes",
        "home": "Home",
        "only_other": "",
        "switch": "Switch to English",
        "date_locale": "nl",
    },
    "en": {
        "home_title": "Omnistry · Small software for the moments between people",
        "home_desc": "Omnistry builds small tools for things that are harder than they need to be. Home of writehe.re and whosthe.re.",
        "notes_title": "Notes · Omnistry",
        "notes_desc": "Notes from Omnistry on design, building and small tools.",
        "notes_h1": "All <em>notes.</em>",
        "notes_empty": "The first note is on its way.",
        "back": "← All notes",
        "home": "Home",
        "only_other": "This note is only available in Dutch for now.",
        "switch": "Wissel naar Nederlands",
        "date_locale": "en",
    },
}
MONTHS = {
    "nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}


def prefix(lang):
    return "" if lang == "nl" else "/en"


def home_url(lang):
    return prefix(lang) + "/"


def notes_url(lang):
    return prefix(lang) + "/notes/"


def note_url(lang, slug):
    return f"{prefix(lang)}/notes/{slug}/"


def other(lang):
    return "en" if lang == "nl" else "nl"


def fmt_date(d, lang):
    return f"{d.day} {MONTHS[lang][d.month - 1]} {d.year}" if lang == "nl" else f"{d.day} {MONTHS[lang][d.month - 1]} {d.year}"


def head_links(path_nl, path_en, lang):
    canon = SITE + (path_nl if lang == "nl" else path_en)
    return "\n".join([
        f'<link rel="canonical" href="{canon}">',
        f'<link rel="alternate" hreflang="nl" href="{SITE}{path_nl}">',
        f'<link rel="alternate" hreflang="en" href="{SITE}{path_en}">',
        f'<link rel="alternate" hreflang="x-default" href="{SITE}{path_nl}">',
    ])


def fill(tpl, values):
    for k, v in values.items():
        tpl = tpl.replace("{{" + k + "}}", str(v))
    left = re.findall(r"\{\{[a-z_]+\}\}", tpl)
    if left:
        raise SystemExit(f"Unfilled placeholders: {set(left)}")
    return tpl


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_notes():
    notes = []
    for f in sorted((ROOT / "content" / "notes").glob("*.md")):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.S)
        meta, body = (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, raw)
        if meta.get("draft"):
            continue
        d = meta.get("date") or dt.date.today()
        if isinstance(d, str):
            d = dt.date.fromisoformat(d[:10])
        if isinstance(d, dt.datetime):
            d = d.date()
        title = str(meta.get("title") or f.stem)
        notes.append({
            "slug": f.stem,
            "date": d,
            "nl": {"title": title, "excerpt": str(meta.get("excerpt") or ""), "body": body.strip()},
            "en": {
                "title": str(meta.get("title_en") or ""),
                "excerpt": str(meta.get("excerpt_en") or ""),
                "body": str(meta.get("body_en") or "").strip(),
            },
        })
    notes.sort(key=lambda n: n["date"], reverse=True)
    return notes


def text(note, lang):
    """The note in this language, falling back to Dutch. Second value: is it a fallback?"""
    t = note[lang]
    if lang == "en" and not t["title"]:
        return note["nl"], True
    if lang == "en":
        return {"title": t["title"], "excerpt": t["excerpt"] or note["nl"]["excerpt"], "body": t["body"] or note["nl"]["body"]}, not t["body"]
    return t, False


def md(s):
    return markdown.markdown(s, extensions=["extra", "sane_lists"])


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    notes = load_notes()
    home_tpl = (ROOT / "src" / "home.html").read_text(encoding="utf-8")
    page_tpl = (ROOT / "src" / "page.html").read_text(encoding="utf-8")
    year = dt.date.today().year

    for lang in LANGS:
        t = T[lang]
        alt = other(lang)

        # Home
        data = []
        for n in notes:
            nl_t, _ = text(n, "nl")
            en_t, _ = text(n, "en")
            data.append({
                "date": n["date"].isoformat(), "url": note_url(lang, n["slug"]),
                "nl": nl_t["title"], "en": en_t["title"], "exNl": nl_t["excerpt"], "exEn": en_t["excerpt"],
            })
        write(OUT / prefix(lang).lstrip("/") / "index.html", fill(home_tpl, {
            "lang": lang, "title": html.escape(t["home_title"]), "description": html.escape(t["home_desc"]),
            "head_links": head_links("/", "/en/", lang), "notes_url": notes_url(lang), "alt_url": home_url(alt),
            "notes_json": json.dumps(data, ensure_ascii=False).replace("</", "<\\/"),
        }))

        common = {
            "lang": lang, "lang_upper": lang.upper(), "alt_lang": alt, "alt_upper": alt.upper(), "alt_label": t["switch"],
            "home_url": home_url(lang), "notes_url": notes_url(lang), "year": year, "t_home": t["home"],
        }

        # Notes overview
        if notes:
            items = "\n".join(
                f'      <li><a href="{note_url(lang, n["slug"])}"><span class="d">{fmt_date(n["date"], lang)}</span>'
                f'<span><b>{html.escape(text(n, lang)[0]["title"])}</b>'
                + (f'<p>{html.escape(text(n, lang)[0]["excerpt"])}</p>' if text(n, lang)[0]["excerpt"] else "")
                + '</span><span class="arr">→</span></a></li>'
                for n in notes)
            body = f'    <ul class="list">\n{items}\n    </ul>'
        else:
            body = f'    <p class="empty">{t["notes_empty"]}</p>'
        write(OUT / prefix(lang).lstrip("/") / "notes" / "index.html", fill(page_tpl, {
            **common, "title": t["notes_title"], "description": html.escape(t["notes_desc"]),
            "head_links": head_links("/notes/", "/en/notes/", lang), "alt_url": notes_url(alt),
            "content": f'    <h1>{t["notes_h1"]}</h1>\n{body}',
        }))

        # Single notes
        for n in notes:
            nt, fallback = text(n, lang)
            only = f'\n    <p class="note-only">{t["only_other"]}</p>' if fallback and t["only_other"] else ""
            lead = f'\n    <p class="lead">{html.escape(nt["excerpt"])}</p>' if nt["excerpt"] else ""
            content = (
                f'    <a class="back" href="{notes_url(lang)}">{t["back"]}</a>\n'
                f'    <time class="date" datetime="{n["date"].isoformat()}">{fmt_date(n["date"], lang)}</time>\n'
                f'    <h1>{html.escape(nt["title"])}</h1>{lead}{only}\n'
                f'    <div class="prose">\n{md(nt["body"])}\n    </div>'
            )
            write(OUT / prefix(lang).lstrip("/") / "notes" / n["slug"] / "index.html", fill(page_tpl, {
                **common, "title": html.escape(nt["title"]) + " · Omnistry",
                "description": html.escape(nt["excerpt"] or nt["title"]),
                "head_links": head_links(f'/notes/{n["slug"]}/', f'/en/notes/{n["slug"]}/', lang),
                "alt_url": note_url(alt, n["slug"]), "content": content,
            }))

    # Sitemap
    urls = ["/", "/en/", "/notes/", "/en/notes/"] + [u for n in notes for u in (note_url("nl", n["slug"]), note_url("en", n["slug"]))]
    write(OUT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(f"  <url><loc>{SITE}{u}</loc></url>" for u in urls) + "\n</urlset>\n")
    write(OUT / "robots.txt", f"User-agent: *\nDisallow: /admin/\nSitemap: {SITE}/sitemap.xml\n")
    write(OUT / ".nojekyll", "")
    print(f"Built {len(notes)} notes into {OUT}")


if __name__ == "__main__":
    build()
