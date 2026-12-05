"""Build the illustrated Kindle-ready EPUB from the chapter files.

    python tools/build_epub.py

Reads   book.json, matter/*.txt, chapters/**/chapterNN_*.txt, illustrations/*.jpg
Writes  dist/<slug>.epub   (upload this to Kindle Direct Publishing)

Only the Python standard library is needed.
"""
import glob
import html
import json
import os
import re
import sys
import zipfile
from xml.dom import minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_book import PARTS, TITLES  # noqa: E402

esc = lambda s: html.escape(s, quote=False)  # noqa: E731

CSS = """
body { font-family: serif; line-height: 1.45; margin: 0 4%; }
h1 { font-size: 1.5em; font-weight: normal; text-align: center; margin: 0.3em 0 1.2em 0; line-height: 1.25; }
h2 { font-size: 0.85em; font-weight: bold; letter-spacing: 0.14em; text-transform: uppercase;
     text-align: center; margin: 2.6em 0 1em 0; page-break-after: avoid; }
p { margin: 0; text-indent: 1.3em; text-align: left; }
p.first, p.plain { text-indent: 0; }
p.plain { margin: 0 0 0.8em 0; }
.center { text-align: center; text-indent: 0; }
.chapnum { text-align: center; text-indent: 0; font-size: 0.85em; letter-spacing: 0.2em;
           text-transform: uppercase; margin: 2em 0 0.4em 0; }
.emblem { text-align: center; margin: 1.2em 0 0.6em 0; }
.emblem img { width: 34%; }
.plate { text-align: center; margin: 1.6em 0; page-break-inside: avoid; }
.plate img { width: 100%; }
.word { text-align: center; margin: 0.5em 0 1.5em 0; }
.word p { text-indent: 0; text-align: center; }
.term { font-size: 2em; letter-spacing: 0.04em; margin: 0; }
.pron { font-size: 0.9em; letter-spacing: 0.08em; margin: 0.2em 0 0.9em 0; }
.def { font-style: italic; margin: 0 6% 0.8em 6%; }
.usage { font-size: 0.92em; margin: 0 8%; }
ul, ol { margin: 0 0 0 1.2em; padding: 0; }
li { margin: 0 0 0.7em 0; }
.step { text-indent: 0; margin: 0 0 0.7em 0; }
.ai { margin: 0 3%; font-style: italic; }
.ai p { text-indent: 0; margin: 0 0 0.8em 0; }
.imprint { border-top: 1px solid #888; border-bottom: 1px solid #888; padding: 1.2em 0 1em 0; margin: 2.6em 0 1em 0; }
.imprint h2 { margin-top: 0; }
.imprint p { text-indent: 0; margin: 0 0 0.8em 0; }
.traitname { text-align: center; font-size: 1.3em; margin: 0 0 1em 0; }
.stem { margin: 1em 4%; padding: 0.8em 1em; border: 1px solid #888; }
.sofar { font-size: 0.85em; font-style: italic; }
.titlepage { text-align: center; margin-top: 22%; }
.titlepage p { text-indent: 0; text-align: center; }
.booktitle { font-size: 2.1em; line-height: 1.2; margin: 0 0 0.6em 0; }
.subtitle { font-size: 1.05em; font-style: italic; margin: 0 8% 3em 8%; }
.author { font-size: 1.2em; letter-spacing: 0.08em; }
.part { text-align: center; margin-top: 28%; }
.part p { text-indent: 0; text-align: center; }
.partnum { font-size: 0.9em; letter-spacing: 0.25em; text-transform: uppercase; margin: 0 0 0.8em 0; }
.parttitle { font-size: 1.8em; margin: 0 0 1.5em 0; }
.partwords { font-style: italic; }
.small { font-size: 0.85em; }
.card p { text-indent: 0; margin: 0 0 0.9em 0; }
.cardnum { font-size: 0.8em; letter-spacing: 0.12em; text-transform: uppercase; }
nav ol { list-style-type: none; margin-left: 0; }
nav ol ol { margin-left: 1.2em; }
nav li { margin: 0.35em 0; }
"""

PAGE = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}" lang="{lang}">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body{attrs}>
{body}
</body>
</html>
"""


def paras(text, first_class="first"):
    """Blank-line separated paragraphs; single newlines become line breaks."""
    out = []
    for i, block in enumerate(p for p in text.split("\n\n") if p.strip()):
        cls = f' class="{first_class}"' if i == 0 and first_class else ""
        out.append(f"<p{cls}>" + "<br/>".join(esc(ln) for ln in block.split("\n")) + "</p>")
    return "\n".join(out)


def plain(text):
    return "\n".join(
        '<p class="plain">' + "<br/>".join(esc(ln) for ln in block.split("\n")) + "</p>"
        for block in text.split("\n\n")
        if block.strip()
    )


def labelled(block, label):
    rest = block[len(label):].strip()
    return f"<b>{esc(label)}</b> {esc(rest)}"


def imprint_html(text):
    blocks = [b for b in text.split("\n\n") if b.strip()]
    out = ['<div class="imprint">', "<h2>Persona Imprint</h2>"]
    head = blocks[0]
    m = re.match(r"(Trait \d+ of \d+):\s*(.+)", head)
    if m:
        out.append(f'<p class="chapnum" style="margin-top:0">{esc(m.group(1))}</p>')
        out.append(f'<p class="traitname">{esc(m.group(2))}</p>')
        blocks = blocks[1:]
    for b in blocks:
        if b.startswith("Ask yourself:"):
            out.append("<p>" + labelled(b, "Ask yourself:") + "</p>")
        elif b.startswith("Write on your page:"):
            out.append('<div class="stem"><p>' + labelled(b, "Write on your page:") + "</p></div>")
        elif b.startswith("Persona so far:"):
            out.append('<p class="sofar">' + esc(b) + "</p>")
        else:
            out.append("<p>" + "<br/>".join(esc(ln) for ln in b.split("\n")) + "</p>")
    out.append("</div>")
    return "\n".join(out)


def chapter_html(num, sec, images):
    word = dict(ln.split(": ", 1) for ln in sec["Word of the Chapter"].split("\n"))
    b = [f'<p class="chapnum">Chapter {num}</p>', f"<h1>{esc(TITLES[num])}</h1>"]
    emblem = f"emblem{num:02d}.jpg"
    if emblem in images:
        b.append(f'<div class="emblem"><img src="images/{emblem}" alt="{html.escape(sec["Visual Representation"])}"/></div>')
    b += [
        '<div class="word">',
        f'<p class="term">{esc(word["Word"])}</p>',
        f'<p class="pron">{esc(word["Pronunciation"])}</p>',
        f'<p class="def">{esc(sec["Definition"])}</p>',
        f'<p class="usage">“{esc(word["Usage"])}”</p>',
        "</div>",
    ]
    plate = f"chapter{num:02d}.jpg"
    if plate in images:
        b.append(f'<div class="plate"><img src="images/{plate}" alt="{html.escape(sec["Chapter Image"])}"/></div>')
    b += ["<h2>The Story</h2>", paras(sec["Story"])]
    b += ["<h2>The Idea</h2>", plain(sec["Concept"])]
    items = [ln[2:].strip() for ln in sec["Evidence / Examples"].split("\n") if ln.startswith("- ")]
    b += ["<h2>The Evidence</h2>", "<ul>"] + [f"<li>{esc(i)}</li>" for i in items] + ["</ul>"]
    b.append("<h2>The Experiment</h2>")
    for ln in sec["Experiment (Experiential Exercise)"].split("\n"):
        m = re.match(r"(Step \d+\.)\s*(.*)", ln)
        if m:
            b.append(f'<p class="step"><b>{m.group(1)}</b> {esc(m.group(2))}</p>')
        elif ln.strip():
            b.append(f'<p class="step">{esc(ln)}</p>')
    b += ["<h2>The AI Reflects</h2>", '<div class="ai">', plain(sec["AI Reflection"]), "</div>"]
    if "Persona Imprint" in sec:
        b.append(imprint_html(sec["Persona Imprint"]))
    return "\n".join(b)


def matter(name):
    """Read matter/<name>.txt: first line is the title, the rest is body text."""
    with open(os.path.join(ROOT, "matter", name + ".txt"), encoding="utf-8") as fh:
        title, _, body = fh.read().strip().partition("\n")
    return title.strip(), body.strip()


def main():
    with open(os.path.join(ROOT, "book.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    lang = meta["language"]
    image_dir = os.path.join(ROOT, "illustrations")
    images = sorted(f for f in os.listdir(image_dir) if f.endswith(".jpg")) if os.path.isdir(image_dir) else []

    chapters = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "chapters", "part*", "chapter*.txt"))):
        part = int(re.search(r"part(\d+)_", path).group(1))
        num = int(re.search(r"chapter(\d+)_", os.path.basename(path)).group(1))
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        chapters[num] = (part, {s["Section"]: s["Explanation"] for s in data["ChapterStructure"]})

    files = []  # (filename, title, body html, toc level or None, body attrs)

    files.append(("title.xhtml", meta["title"], "\n".join([
        '<div class="titlepage">',
        f'<p class="booktitle">{esc(meta["title"])}</p>',
        f'<p class="subtitle">{esc(meta["subtitle"])}</p>',
        f'<p class="author">{esc(meta["author"])}</p>',
        "</div>"]), None, ' epub:type="titlepage"'))

    title, body = matter("copyright")
    body = body.replace("{title}", meta["title"]).replace("{author}", meta["author"]).replace("{year}", str(meta["year"]))
    files.append(("copyright.xhtml", title, '<div class="small" style="margin-top:30%">' + plain(body) + "</div>", None, ""))

    files.append(("toc", "Contents", None, None, ""))  # placeholder, filled below

    title, body = matter("before-you-begin")
    files.append(("begin.xhtml", title, f"<h1>{esc(title)}</h1>\n" + paras(body), 0, ' epub:type="bodymatter"'))

    stems = []
    current_part = None
    for num in sorted(chapters):
        part, sec = chapters[num]
        if part != current_part:
            numeral, name = PARTS[part]
            words = " · ".join(
                chapters[n][1]["Word of the Chapter"].split("\n")[0].split(": ", 1)[1]
                for n in sorted(chapters) if chapters[n][0] == part)
            files.append((f"part{part}.xhtml", f"Part {numeral}: {name}", "\n".join([
                '<div class="part">', f'<p class="partnum">Part {numeral}</p>',
                f'<p class="parttitle">{esc(name)}</p>', f'<p class="partwords">{esc(words)}</p>', "</div>"]), 0, ""))
            current_part = part
        files.append((f"chapter{num:02d}.xhtml", f"{num}. {TITLES[num]}", chapter_html(num, sec, images), 1, ""))
        m = re.search(r"^Trait \d+ of \d+:\s*(.+)$", sec.get("Persona Imprint", ""), flags=re.M)
        s = re.search(r"^Write on your page:\s*(.+)$", sec.get("Persona Imprint", ""), flags=re.M)
        if m and s:
            stems.append((num, m.group(1).strip(), s.group(1).strip()))

    if stems:
        title, body = matter("your-persona-page")
        card = [f"<h1>{esc(title)}</h1>", plain(body), '<div class="card">']
        for num, trait, stem in stems:
            card.append(f'<p><span class="cardnum">{num}. {esc(trait)}</span><br/>{esc(stem.strip("“”"))}</p>')
        card.append("</div>")
        files.append(("persona-page.xhtml", title, "\n".join(card), 0, ""))

    for name in ("how-this-book-was-made",):
        title, body = matter(name)
        files.append((name + ".xhtml", title, f"<h1>{esc(title)}</h1>\n" + plain(body), 0, ""))

    # --- navigation
    nav = ['<nav epub:type="toc" id="toc">', "<h1>Contents</h1>", "<ol>"]
    open_sub = False
    for fname, title, body, level, _ in files:
        if level is None or body is None:
            continue
        if level == 0:
            if open_sub:
                nav.append("</ol></li>")
                open_sub = False
            if fname.startswith("part"):
                nav.append(f'<li><a href="{fname}">{esc(title)}</a><ol>')
                open_sub = True
            else:
                nav.append(f'<li><a href="{fname}">{esc(title)}</a></li>')
        else:
            nav.append(f'<li><a href="{fname}">{esc(title)}</a></li>')
    if open_sub:
        nav.append("</ol></li>")
    nav += ["</ol>", "</nav>",
            '<nav epub:type="landmarks" hidden="hidden"><ol>',
            '<li><a epub:type="toc" href="nav.xhtml">Contents</a></li>',
            '<li><a epub:type="bodymatter" href="begin.xhtml">Start of Content</a></li>',
            "</ol></nav>"]
    files = [("nav.xhtml", "Contents", "\n".join(nav), None, "") if f[0] == "toc" else f for f in files]

    # --- package
    manifest, spine, ncx = [], [], []
    manifest.append('<item id="css" href="style.css" media-type="text/css"/>')
    manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    for i, (fname, title, body, level, attrs) in enumerate(files):
        fid = "f" + re.sub(r"\W", "", fname.split(".")[0])
        props = ' properties="nav"' if fname == "nav.xhtml" else ""
        manifest.append(f'<item id="{fid}" href="{fname}" media-type="application/xhtml+xml"{props}/>')
        spine.append(f'<itemref idref="{fid}"/>')
        if level is not None:
            ncx.append((fname, title))
    for img in images:
        iid = "img-" + img.split(".")[0]
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        manifest.append(f'<item id="{iid}" href="images/{img}" media-type="image/jpeg"{props}/>')

    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{lang}">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">urn:uuid:{meta["uuid"]}</dc:identifier>
<dc:title>{esc(meta["title"])}</dc:title>
<dc:creator>{esc(meta["author"])}</dc:creator>
<dc:language>{lang}</dc:language>
<dc:description>{esc(meta["description"])}</dc:description>
<dc:date>{meta["year"]}</dc:date>
<meta property="dcterms:modified">{meta["modified"]}</meta>
<meta name="cover" content="img-cover"/>
</metadata>
<manifest>
{chr(10).join(manifest)}
</manifest>
<spine toc="ncx">
{chr(10).join(spine)}
</spine>
</package>
"""
    ncx_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
<head><meta name="dtb:uid" content="urn:uuid:{meta["uuid"]}"/><meta name="dtb:depth" content="1"/>
<meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head>
<docTitle><text>{esc(meta["title"])}</text></docTitle>
<navMap>
""" + "\n".join(
        f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{esc(t)}</text></navLabel><content src="{f}"/></navPoint>'
        for i, (f, t) in enumerate(ncx, 1)) + "\n</navMap>\n</ncx>\n"

    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    target = os.path.join(ROOT, "dist", meta["slug"] + ".epub")
    words = 0
    with zipfile.ZipFile(target, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", zipfile.ZIP_DEFLATED)
        for name, text in (("content.opf", opf), ("toc.ncx", ncx_xml)):
            minidom.parseString(text.encode("utf-8"))
            z.writestr("OEBPS/" + name, text, zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.strip() + "\n", zipfile.ZIP_DEFLATED)
        for fname, title, body, level, attrs in files:
            page = PAGE.format(lang=lang, title=esc(title), attrs=attrs, body=body)
            minidom.parseString(page.encode("utf-8"))  # fail loudly on malformed XHTML
            words += len(re.sub(r"<[^>]+>", " ", body).split())
            z.writestr("OEBPS/" + fname, page, zipfile.ZIP_DEFLATED)
        for img in images:
            z.write(os.path.join(image_dir, img), "OEBPS/images/" + img, zipfile.ZIP_STORED)

    size = os.path.getsize(target) / 1e6
    missing = [n for n in sorted(chapters) if f"chapter{n:02d}.jpg" not in images]
    print(f"{os.path.relpath(target, ROOT)}: {len(chapters)} chapters, {words:,} words, "
          f"{len(images)} images, {size:.1f} MB")
    if "cover.jpg" not in images:
        print("warning: illustrations/cover.jpg is missing")
    if missing:
        print("warning: no illustration for chapters", missing)


if __name__ == "__main__":
    main()
