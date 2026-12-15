"""Audit each matched source, rendered chapter and local illustration."""

from collections import Counter

from lxml import html
from PIL import Image

from fetch import ARCS, CACHE, english_links
from reader import LIBRARY, catalog, render


def clean(text):
    return "".join(c for c in text if c.isalnum())


def check_text(num, source, rendered):
    expected = clean(source.text_content())
    actual = clean(rendered.text_content())
    if expected != actual:
        at = next(
            (i for i, (a, b) in enumerate(zip(expected, actual)) if a != b),
            min(len(expected), len(actual)),
        )
        print(
            "Mismatch",
            num,
            len(expected) - len(actual),
            repr(expected[at - 12 : at + 22]),
            repr(actual[at - 12 : at + 22]),
        )
        return False
    return True


def verify():
    index = catalog()
    chapters = index["chapters"]
    sources = {
        url: CACHE / f"en-{arc}-{i:03}"
        for arc in ARCS
        for i, (url, _) in enumerate(english_links(arc), 1)
    }
    assert len(sources) == sum("url" in r for r in chapters)
    counts = Counter()
    assets = set()
    failures = []
    for arc in index["arcs"].values():
        assets.add(arc["cover"])
    for row in chapters:
        num = row["id"]
        jp = LIBRARY / "japanese" / row["file"]
        if jp.exists():
            source = html.fromstring((CACHE / f"jp-{num}").read_text())
            assert clean(row["jpTitle"]) in clean(source.findtext(".//title")), num
            body = source.find(".//div[@class='p-novel__body']")
            jptext = jp.read_text().replace("### 前書き", "").replace("### 後書き", "")
            if not check_text(num, body, html.fromstring(render(jptext))):
                failures.append(num)
            counts["Japanese"] += 1
        else:
            counts["Missing Japanese"] += 1
        if not row.get("url"):
            continue
        file = LIBRARY / "original" / row["file"]
        assert file.is_file() and (LIBRARY / "english" / row["file"]).is_file()
        source = html.fromstring(sources[row["url"]].read_text()).find(
            ".//div[@class='entry-content']"
        )
        for part in source.xpath(
            './/style|.//script|.//blockquote[@class="twitter-tweet"]'
        ):
            part.drop_tree()
        markup = render(row["credits"]) + render(file.read_text())
        content = html.fromstring("<div>" + markup + "</div>")
        images = content.findall(".//img")
        counts["Image references"] += len(images)
        counts["Unavailable"] += len(row["missing"])
        assert len(source.findall(".//img")) == sum(
            i.get("alt") != "Animation" for i in images
        ) + len(row["missing"]), num
        for img in images:
            assert img.get("src").startswith("/images/"), num
            assets.add(img.get("src").split("/")[-1])
        for a in content.findall(".//a"):
            if a.get("href", "").endswith(".mp4"):
                assets.add(a.get("href").split("/")[-1])
            if a.text_content() == "Illustration unavailable":
                a.drop_tree()
        if not check_text(num, source, content):
            failures.append(num)
        counts["English"] += 1
    for name in assets:
        path = LIBRARY / "images" / name
        assert path.stat().st_size > 0
        if path.suffix != ".mp4":
            with Image.open(path) as image:
                image.verify()
    print(counts, len(assets), "unique assets", len(failures), "text mismatches")
    if failures or counts["Missing Japanese"] or counts["Unavailable"]:
        raise SystemExit(1)


if __name__ == "__main__":
    verify()
