"""Save original illustrations locally and record the URL and dimensions."""

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, SoupStrainer
from PIL import Image

from fetch import ARCS, CACHE, WCT, english_links, fetch

CLIPS = {
    "1502785169085902849": "FNr3IjOVQAEWo-p",
    "1611158296681123844": "Flv7yAaXgAEu6td",
}
IMAGES = Path("library/images")
INDEX = Path("data/images.json")
# Original embedded image URLs that now return 404. Use recorded public snapshots.
ARCHIVE = {
    "E4Pm-44VgAEuyaG": "20211102074237",
    "E1cQDp8VIAkeRPa": "20250702043609",
    "FaSxZLlaAAAKIFW": "20260730151235",
    "FaSo5o2aAAAfqsT": "20250722055137",
    "FnSbo5RaMAMLJHL": "20230408203551",
}


def urls(tag):
    src = urljoin(WCT, tag.get("data-src") or tag["src"])
    yield src
    if stamp := ARCHIVE.get(Path(urlsplit(src).path).name):
        yield f"https://web.archive.org/web/{stamp}id_/{src}"
    if tag.parent.name == "a":
        link = urljoin(WCT, tag.parent.get("href", ""))
        if Path(urlsplit(link).path).suffix.lower() in (
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".gif",
        ):
            yield link
    if src.startswith(WCT) and "?" in src:
        yield src.split("?")[0]


def get_image(url):
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    tmp = IMAGES / (key + ".part")
    if subprocess.run(
        ["curl", "-fsSL", "--proto", "=https", "--max-time", "55", url, "-o", str(tmp)],
        check=False,
    ).returncode:
        return
    try:
        with Image.open(tmp) as img:
            width, height = img.size
            ext = {
                "JPEG": "jpg",
                "PNG": "png",
                "WEBP": "webp",
                "GIF": "gif",
                "AVIF": "avif",
            }[img.format]
            img.verify()
    except (OSError, KeyError, ValueError, SyntaxError) as exc:
        print(url, exc, flush=True)
        return
    name = key + "." + ext
    tmp.replace(IMAGES / name)
    return {"name": name, "width": width, "height": height, "url": url}


def sources():
    for arc in ARCS:
        yield CACHE / f"a{arc}"
        for i in range(1, len(english_links(arc)) + 1):
            yield CACHE / f"en-{arc}-{i:03}"
    yield from CACHE.glob("jp-*")


def main():
    IMAGES.mkdir(exist_ok=True, parents=True)
    index = json.loads(INDEX.read_text()) if INDEX.exists() else {}
    for key in CLIPS.values():
        fetch(
            IMAGES / (key + ".jpg"),
            f"https://pbs.twimg.com/tweet_video_thumb/{key}.jpg",
        )
        fetch(IMAGES / (key + ".mp4"), f"https://video.twimg.com/tweet_video/{key}.mp4")
    for path in sources():
        if "--follow" in sys.argv:
            for _ in range(25):
                if path.exists():
                    break
                time.sleep(2)
        if not path.exists():
            continue
        tree = BeautifulSoup(
            path.read_text(),
            "html.parser",
            parse_only=SoupStrainer(
                class_="p-novel__body"
                if path.name.startswith("jp-")
                else "entry-content"
            ),
        )
        for tag in tree.select("img[src]"):
            src, *rest = urls(tag)
            if src in index and (IMAGES / index[src]["name"]).exists():
                continue
            for url in dict.fromkeys([src] + rest):
                time.sleep(0.28)
                info = get_image(url)
                if info:
                    index[src] = info
                    INDEX.with_suffix(".tmp").write_text(
                        json.dumps(index, ensure_ascii=False, indent=2)
                    )
                    INDEX.with_suffix(".tmp").replace(INDEX)
                    print(path.name, len(index), info["name"], flush=True)
                    break
            else:
                print("FAILED", path.name, src, flush=True)


if __name__ == "__main__":
    main()
