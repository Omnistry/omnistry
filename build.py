"""Builds the Omnistry site into _site/.

Dutch lives at /, English at /en/. Notes come from content/notes/*.md
(written by hand or through the CMS at /admin/).

Run locally:  pip install markdown pyyaml  &&  python build.py
"""
import datetime as dt
import html
from urllib.parse import quote
import hashlib as _h
CSS_V = _h.md5(open(__import__("os").path.join(__import__("os").path.dirname(__file__) or ".", "static/assets/note.css"),"rb").read()).hexdigest()[:8]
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
        "notes_sub": "Korte stukken over AI, design en bouwen. Wat ik leer terwijl ik kleine tools maak.",
        "read_on": "Lees verder",
        "notes_empty": "De eerste note komt eraan.",
        "back": "← Alle notes",
        "home": "Home",
        "only_other": "",
        "switch": "Switch to English",
        "date_locale": "nl",
        "t_date": "Datum",
        "t_read": "Leestijd",
        "t_min": "min lezen",
        "t_toc": "Inhoud",
    },
    "en": {
        "home_title": "Omnistry · Small software for the moments between people",
        "home_desc": "Omnistry builds small tools for things that are harder than they need to be. Home of writehe.re and whosthe.re.",
        "notes_title": "Notes · Omnistry",
        "notes_desc": "Notes from Omnistry on design, building and small tools.",
        "notes_h1": "All <em>notes.</em>",
        "notes_sub": "Short reads on AI, design and building. What I learn while making small tools.",
        "read_on": "Read on",
        "notes_empty": "The first note is on its way.",
        "back": "← All notes",
        "home": "Home",
        "only_other": "This note is only available in Dutch for now.",
        "switch": "Wissel naar Nederlands",
        "date_locale": "en",
        "t_date": "Date",
        "t_read": "Reading time",
        "t_min": "min read",
        "t_toc": "Contents",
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


def head_links(path_nl, path_en, lang, title="", desc="", image="/og-image.jpg", kind="website"):
    canon = SITE + (path_nl if lang == "nl" else path_en)
    img = image if image.startswith("http") else SITE + image
    return "\n".join([
        f'<link rel="canonical" href="{canon}">',
        f'<link rel="alternate" hreflang="nl" href="{SITE}{path_nl}">',
        f'<link rel="alternate" hreflang="en" href="{SITE}{path_en}">',
        f'<link rel="alternate" hreflang="x-default" href="{SITE}{path_nl}">',
        '<meta property="og:site_name" content="Omnistry">',
        f'<meta property="og:type" content="{kind}">',
        f'<meta property="og:url" content="{canon}">',
        f'<meta property="og:title" content="{title}">',
        f'<meta property="og:description" content="{desc}">',
        f'<meta property="og:image" content="{img}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:locale" content="{"nl_NL" if lang == "nl" else "en_GB"}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{title}">',
        f'<meta name="twitter:description" content="{desc}">',
        f'<meta name="twitter:image" content="{img}">',
    ])


def og_for_note(n):
    """Share image for a note: its cover centred on the paper colour at 1200x630
    (transparent PNGs otherwise turn black in WhatsApp/LinkedIn). Falls back to the default."""
    if not n["image"]:
        return "/og-image.jpg"
    try:
        from PIL import Image
        from urllib.parse import unquote
        src = ROOT / "static" / unquote(n["image"]).lstrip("/")
        im = Image.open(src).convert("RGBA")
        im.thumbnail((1080, 540), Image.LANCZOS)
        bg = Image.new("RGBA", (1200, 630), (243, 241, 236, 255))
        bg.alpha_composite(im, ((1200 - im.width) // 2, (630 - im.height) // 2))
        out = OUT / "og" / f'{n["slug"]}.jpg'
        out.parent.mkdir(parents=True, exist_ok=True)
        bg.convert("RGB").save(out, quality=88)
        return f'/og/{n["slug"]}.jpg'
    except Exception as e:
        print("og image skipped for", n["slug"], e)
        return "/og-image.jpg"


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
            "image": quote(str(meta.get("image") or ""), safe="/:.-_~%"),
            "card_image": quote(str(meta.get("card_image") or ""), safe="/:.-_~%"),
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


def md_toc(s):
    """Markdown to HTML with ids on headings, plus the h2/h3 list for the table of contents."""
    m = markdown.Markdown(extensions=["extra", "sane_lists", "toc"], extension_configs={"toc": {"toc_depth": "2-3"}})
    body = m.convert(s)
    items = []

    def walk(tokens):
        for t in tokens:
            items.append((t["level"], t["id"], t["name"]))
            walk(t.get("children", []))

    walk(m.toc_tokens)
    return body, [i for i in items if i[0] in (2, 3)]


def reading_minutes(s):
    words = len(re.findall(r"\w+", re.sub(r"[#>*_`\[\]()!-]", " ", s)))
    return max(1, round(words / 200))


def note_shell(home_tpl, home):
    """Homepage nav + footer + scripts around a note. Section links point back to the homepage."""
    head, rest = home_tpl.split("<!--NOTE-CUT-START-->", 1)
    _, tail = rest.split("<!--NOTE-CUT-END-->", 1)

    def fix(part):
        # only links (<a ...>), never <use href="#omx"> inside the logo svgs
        part = re.sub(r'(<a\b[^>]*?)href="#([a-z][\w-]*)"', lambda m: f'{m.group(1)}href="{home}#{m.group(2)}"', part)
        return re.sub(r'(<a\b[^>]*?)href="#"', lambda m: f'{m.group(1)}href="{home}"', part)

    head = fix(head).replace('<div class="screen">', '<div class="screen np-screen">', 1)
    head = head.replace("</head>", '<link rel="stylesheet" href="/assets/note.css?v=' + CSS_V + '">\n</head>', 1)
    return fix(head) + "</div>\n{{content}}\n" + fix(tail)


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
            "head_links": head_links("/", "/en/", lang, html.escape(t["home_title"]), html.escape(t["home_desc"])), "notes_url": notes_url(lang), "alt_url": home_url(alt),
            "notes_json": json.dumps(data, ensure_ascii=False).replace("</", "<\\/"),
        }))

        common = {
            "lang": lang, "lang_upper": lang.upper(), "alt_lang": alt, "alt_upper": alt.upper(), "alt_label": t["switch"],
            "home_url": home_url(lang), "notes_url": notes_url(lang), "year": year, "t_home": t["home"],
        }

        # Shared for every page that uses the homepage nav (notes overview + single notes)
        shell = note_shell(home_tpl, home_url(lang))
        nav_data = []
        for m in notes:
            a_nl, _ = text(m, "nl")
            a_en, _ = text(m, "en")
            nav_data.append({
                "date": m["date"].isoformat(), "url": note_url(lang, m["slug"]),
                "nl": a_nl["title"], "en": a_en["title"], "exNl": a_nl["excerpt"], "exEn": a_en["excerpt"],
            })
        nav_json = json.dumps(nav_data, ensure_ascii=False).replace("</", "<\\/")
        clock = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="8" cy="8" r="6"/><path d="M8 4.5V8l2.5 1.5"/></svg>'

        # Notes overview
        if notes:
            def meta(n):
                nt, _ = text(n, lang)
                return (f'<span class="nl-meta"><time datetime="{n["date"].isoformat()}">{fmt_date(n["date"], lang)}</time>'
                        f'<i></i>{clock}{reading_minutes(nt["body"])} {t["t_min"]}</span>')

            ph = '<span class="nl-ph" aria-hidden="true"><svg viewBox="0 0 1000 1060" fill="currentColor"><use href="#omx"/></svg></span>'
            cards = ""
            for n in notes:
                nt, _ = text(n, lang)
                # Overview tile: always the dark grid; your own transparent icon replaces the logo
                img = (f'<span class="nl-ph" aria-hidden="true"><img class="nl-icon" src="{html.escape(n["card_image"])}" alt="" loading="lazy"></span>'
                       if n["card_image"] else ph)
                cards += (f'\n        <a class="nl-card" href="{note_url(lang, n["slug"])}">'
                          f'<span class="nl-img">{img}</span>'
                          f'<span class="nl-txt">{meta(n)}<b>{html.escape(nt["title"])}</b>'
                          + (f'<span class="nl-ex">{html.escape(nt["excerpt"])}</span>' if nt["excerpt"] else "")
                          + '</span></a>')
            listing = f'\n      <div class="nl-grid">{cards}\n      </div>'
        else:
            listing = f'\n      <p class="nl-empty">{t["notes_empty"]}</p>'
        content = f'''<main class="np">
  <header class="np-head">
    <div class="np-grid">
      <div class="np-head-in">
        <h1>{t["notes_h1"]}</h1>
        <p class="np-lead nl-lead">{t["notes_sub"]}</p>
      </div>
    </div>
  </header>
  <div class="np-body nl-body">
    <div class="nl-wrap">{listing}
    </div>
  </div>
</main>'''
        write(OUT / prefix(lang).lstrip("/") / "notes" / "index.html", fill(shell.replace("{{content}}", content), {
            "lang": lang, "title": t["notes_title"], "description": html.escape(t["notes_desc"]),
            "head_links": head_links("/notes/", "/en/notes/", lang, t["notes_title"], html.escape(t["notes_desc"])),
            "notes_url": notes_url(lang), "alt_url": notes_url(alt), "notes_json": nav_json,
        }))

        # Single notes
        for n in notes:
            nt, fallback = text(n, lang)
            og_img = og_for_note(n)
            body_html, toc = md_toc(nt["body"])
            only = f'\n        <p class="np-only">{t["only_other"]}</p>' if fallback and t["only_other"] else ""
            lead = f'\n        <p class="np-lead">{html.escape(nt["excerpt"])}</p>' if nt["excerpt"] else ""
            cover = (f'\n        <img class="np-cover" src="{html.escape(n["image"])}" alt="{html.escape(nt["title"])}">'
                     if n["image"] else "")
            toc_html = ""
            if toc:
                lis = "".join(f'<li class="lv{lv}"><a href="#{hid}">{name}</a></li>' for lv, hid, name in toc)
                toc_html = f'\n          <div class="np-toc" role="navigation" aria-label="{t["t_toc"]}"><h6>{t["t_toc"]}</h6><ol>{lis}</ol></div>'
            content = f'''<main class="np">
  <header class="np-head">
    <div class="np-grid">
      <div class="np-head-in">
        <a class="np-back" href="{notes_url(lang)}">{t["back"]}</a>
        <h1>{html.escape(nt["title"])}</h1>{lead}{only}
      </div>
    </div>
  </header>
  <div class="np-body">
    <div class="np-grid">
      <aside class="np-side">
        <div class="np-side-in">
          <dl class="np-meta">
            <div><dt>{t["t_date"]}</dt><dd><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="2" y="3" width="12" height="11" rx="2"/><path d="M2 6.5h12M5.5 1.5v3M10.5 1.5v3"/></svg><time datetime="{n["date"].isoformat()}">{fmt_date(n["date"], lang)}</time></dd></div>
            <div><dt>{t["t_read"]}</dt><dd><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="8" cy="8" r="6"/><path d="M8 4.5V8l2.5 1.5"/></svg>{reading_minutes(nt["body"])} {t["t_min"]}</dd></div>
          </dl>{toc_html}
        </div>
      </aside>
      <article class="np-article">{cover}
        <div class="np-prose">
{body_html}
        </div>
        <div class="np-end"><a href="{notes_url(lang)}">{t["back"]}</a></div>
      </article>
    </div>
  </div>
</main>
<script>
  // Table of contents: highlight the section that is being read
  (function(){{
    var links=[].slice.call(document.querySelectorAll(".np-toc a")); if(!links.length) return;
    var heads=links.map(function(a){{return document.getElementById(a.getAttribute("href").slice(1))}}).filter(Boolean);
    function update(){{
      var cur=heads[0];
      heads.forEach(function(h){{if(h.getBoundingClientRect().top<160) cur=h}});
      links.forEach(function(a){{a.classList.toggle("on",a.getAttribute("href")==="#"+cur.id)}});
    }}
    addEventListener("scroll",update,{{passive:true}}); update();
  }})();
</script>'''
            page = shell.replace("{{content}}", content)
            write(OUT / prefix(lang).lstrip("/") / "notes" / n["slug"] / "index.html", fill(page, {
                "lang": lang, "title": html.escape(nt["title"]) + " · Omnistry",
                "description": html.escape(nt["excerpt"] or nt["title"]),
                "head_links": head_links(f'/notes/{n["slug"]}/', f'/en/notes/{n["slug"]}/', lang,
                                         html.escape(nt["title"]), html.escape(nt["excerpt"] or nt["title"]), og_img, "article"),
                "notes_url": notes_url(lang), "alt_url": note_url(alt, n["slug"]),
                "notes_json": nav_json,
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
