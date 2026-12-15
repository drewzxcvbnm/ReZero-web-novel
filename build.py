"""Pair index entries, extract Markdown and seed the editable reading copy."""

import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote, urljoin

from lxml import html

from fetch import ARCS, CACHE, JP, WCT, english_links
from images import CLIPS, INDEX

ROOT = Path("library")
DIVIDER = re.compile(r"^[※△▼◇◆\s]{3,}$")
ARC_NAMES = dict(zip(ARCS, ("七", "八", "九", "十")))
JP_LABELS = {"幕間": "Interlude", "終幕": "Curtain’s Close"}


def japanese_index():
    arc = None
    for page in sorted(CACHE.glob("j[0-9]*"), key=lambda f: int(f.name[1:])):
        for a in html.fromstring(page.read_text()).findall(
            ".//a[@class='p-eplist__subtitle']"
        ):
            title = a.text_content().strip()
            num = int(a.get("href").strip("/").split("/")[-1])
            match = re.match(r"第(七|八|九|十)章(\d+Ｂ?|幕間|終幕)", title)
            if match:
                arc = next(n for n, v in ARC_NAMES.items() if v == match[1])
                label = JP_LABELS.get(
                    match[2], "Chapter " + unicodedata.normalize("NFKC", match[2])
                )
            elif arc and "ＥＸ" in title:
                label = "EX"
            elif arc:
                raise ValueError(title)
            else:
                continue
            yield {
                "id": num,
                "arc": arc,
                "label": label,
                "jpTitle": title,
                "jpUrl": urljoin(JP, a.get("href")),
            }


def load_image(src, images, missing):
    url = urljoin(WCT, src)
    if url in images:
        return "![Illustration](../../images/" + images[url]["name"] + ")"
    missing.append(url)
    return "[Illustration unavailable](" + url + ")"


def inline(node, images, missing):
    if node.tag in ("script", "style") or not isinstance(node.tag, str):
        return ""
    if node.get("class") == "twitter-tweet":
        for link in node.findall(".//a"):
            for status, key in CLIPS.items():
                if status in link.get("href", ""):
                    return f"[![Animation](../../images/{key}.jpg)](../../images/{key}.mp4)"
    if node.tag == "img":
        return (
            "\n\n"
            + load_image(node.get("data-src") or node.get("src"), images, missing)
            + "\n\n"
        )
    if node.tag == "br":
        return "  \n"
    if node.tag == "hr":
        return "---"
    text = (node.text or "") + "".join(
        inline(child, images, missing) + (child.tail or "") for child in node
    )
    text = text.replace("\xa0", " ")
    if node.tag in ("b", "strong", "em", "i") and text.strip():
        delim = "**" if node.tag in ("strong", "b") else "*"
        return (
            (" " if text[0].isspace() else "")
            + delim
            + text.strip()
            + delim
            + (" " if text[-1].isspace() else "")
        )
    if (
        node.tag == "a"
        and node.get("href")
        and text.strip()
        and not node.findall(".//img")
    ):
        href = quote(node.get("href").strip(), safe=":/?=#%&+.,-_~")
        return "[" + text.strip() + "](" + href + ")"
    if node.tag == "li":
        return "- " + text.strip() + "\n"
    if node.tag == "p":
        return text.strip() + "\n\n"
    return text


def blocks(node):
    for child in node:
        if child.tag in ("div", "header", "section") and child.find(".//p") is not None:
            yield from blocks(child)
        else:
            yield child


def english(path, images):
    doc = html.fromstring(path.read_text())
    content = doc.find(".//div[@class='entry-content']")
    missing = []
    parts = []
    for block in blocks(content):
        md = inline(block, images, missing).strip()
        if md:
            parts.extend(m.strip() for m in re.split(r"\n\s*\n", md) if m.strip())
    # Credits are bracketed by section marks. Keep notices with the credits.
    art = next(
        (
            i
            for i, p in enumerate(parts[:35])
            if re.search("art source|illustration source", p, re.IGNORECASE)
        ),
        None,
    )
    cut = next(
        (
            i
            for i, p in enumerate(parts[:40])
            if i > (art or 4) and DIVIDER.fullmatch(p)
        ),
        None,
    )
    if cut is None:
        print("No credits block found, keeping the full article", path)
        cut = -1
    elif re.search(
        "machine translation|all rights|this chapter|this translation",
        parts[cut + 1],
        re.IGNORECASE,
    ):
        cut = next(
            (i for i in range(cut + 2, cut + 7) if DIVIDER.fullmatch(parts[i])), cut
        )
    credits = []
    body = []
    for i, p in enumerate(parts):
        if i <= cut and not p.startswith(("![", "[![", "[Illustration unavailable]")):
            if not DIVIDER.fullmatch(p):
                credits.append(p)
        else:
            body.append(p)
    title = doc.findtext(".//title").split(" |")[0].strip()
    return title, "\n\n".join(body) + "\n", "\n\n".join(credits), missing


def japanese(path, images):
    doc = html.fromstring(path.read_text())
    content = doc.find(".//div[@class='p-novel__body']")
    out = []
    for part in content.findall("div"):
        classes = part.get("class", "")
        if "preface" in classes:
            out.append("### 前書き")
        if "afterword" in classes:
            out.append("### 後書き")
        for p in part.findall("p"):
            # Preserve the Japanese ruby readings as parenthetical text.
            text = inline(p, images, []).rstrip()
            if text:
                out.append(text)
        if "preface" in classes:
            out.append("---")
    return "\n\n".join(out) + "\n"


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def main(partial=False):
    images = json.loads(INDEX.read_text())
    rows = list(japanese_index())
    for r in rows:
        r["file"] = f"arc-{r['arc']:02}/{r['id']}.md"
    assert [r["id"] for r in rows] == list(range(rows[0]["id"], rows[-1]["id"] + 1))
    arcs = {}
    audit = []
    for arc in ARCS:
        doc = html.fromstring((CACHE / f"a{arc}").read_text())
        cover = doc.find(".//div[@class='entry-content']//img").get("src")
        arcs[arc] = {
            "name": doc.findtext(".//title").split(" |")[0].split(": ", 1)[1],
            "cover": images.get(cover, {}).get("name"),
        }
        links = english_links(arc)
        paired = [r for r in rows if r["arc"] == arc and r["label"] != "EX"]
        if len(links) > len(paired):
            raise ValueError("Missing Japanese index entries")
        for i, (r, (url, toc)) in enumerate(zip(paired, links), 1):
            path = CACHE / f"en-{arc}-{i:03}"
            if partial and not path.exists():
                continue
            title, body, credits, missing = english(path, images)
            if not re.match(
                rf"Arc {arc},\s*{r['label']}(?![\dB])", title, re.IGNORECASE
            ):
                print("Check match", r["id"], r["label"], title)
                if not toc.startswith(r["label"] + ":"):
                    raise ValueError(url)
            name = (
                title.split("“", 1)[-1].removesuffix("”")
                if "“" in title
                else toc.partition(":")[2].strip()
            )
            r.update(title=name.strip(), url=url, credits=credits, missing=missing)
            file = r["file"]
            original = ROOT / "original" / file
            edit = ROOT / "english" / file
            untouched = not edit.exists() or (
                original.exists() and edit.read_bytes() == original.read_bytes()
            )
            save(original, body)
            if untouched:
                save(edit, body)
            prose = [
                p
                for p in body.split("\n\n")
                if not p.startswith(("![", "[Illustration"))
            ]
            audit.append(
                f"{path.name} {r['id']} {len(body)} {len(credits)} {name} | {prose[0][:68]}"
            )
            for src in missing:
                print("Missing image", path, src)
    for r in rows:
        path = CACHE / f"jp-{r['id']}"
        if partial and not path.exists():
            continue
        jp = japanese(path, images)
        if not jp.strip():
            raise ValueError(path)
        save(ROOT / "japanese" / r["file"], jp)
    save(Path("data/audit.txt"), "\n".join(audit))
    save(
        ROOT / "index.json",
        json.dumps({"arcs": arcs, "chapters": rows}, ensure_ascii=False, indent=2),
    )
    print(len(audit), "English,", len(rows), "Japanese entries")


if __name__ == "__main__":
    import sys

    main("--partial" in sys.argv)
