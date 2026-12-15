"""Resumable download for personal reading. One sequential queue per site."""

import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

CACHE = Path("data/cache")
CACHE.mkdir(exist_ok=True, parents=True)
WCT = "https://witchculttranslation.com/"
JP = "https://ncode.syosetu.com/n2267be/"
ARCS = range(7, 11)


def fetch(path, url, refresh=False):
    if path.exists() and not refresh:
        return
    tmp = path.with_suffix(".part")
    for wait in (0, 3, 10):
        time.sleep(wait)
        result = subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "60",
                "--compressed",
                "--proto",
                "=https",
                url,
                "-o",
                str(tmp),
            ],
            check=False,
        )
        if result.returncode == 0 and tmp.stat().st_size:
            tmp.replace(path)
            print(path, path.stat().st_size, flush=True)
            return
    raise RuntimeError(url)


def soup(path):
    return BeautifulSoup(path.read_text(), "html.parser")


def english_links(arc):
    links = {}
    for a in soup(CACHE / f"a{arc}").select(".entry-content a[href]"):
        url = urljoin(WCT, a["href"])
        if re.match(WCT + r"20\d\d/", url):
            links.setdefault(url, a.get_text(strip=True))
    return list(links.items())


def english(refresh):
    for arc in ARCS:
        fetch(CACHE / f"a{arc}", WCT + f"arc-{arc}/", refresh)
        for i, (url, title) in enumerate(english_links(arc), 1):
            path = CACHE / f"en-{arc}-{i:03}"
            if not path.exists():
                time.sleep(0.45)
                fetch(path, url)


def japanese(refresh):
    page = 5
    started = False
    while True:
        path = CACHE / f"j{page}"
        if not path.exists() or refresh:
            time.sleep(1.1)
            fetch(path, JP + f"?p={page}", refresh)
        doc = soup(path)
        episodes = doc.select(".p-eplist__subtitle")
        if not episodes:
            raise ValueError(path)
        for link in episodes:
            if link.get_text(strip=True).startswith("第七章"):
                started = True
            if started:
                num = int(link["href"].strip("/").split("/")[-1])
                target = CACHE / f"jp-{num}"
                if not target.exists():
                    time.sleep(1.07)
                    fetch(target, urljoin(JP, link["href"]))
        if not doc.select_one(f'a[href$="?p={page + 1}"]') and len(episodes) < 100:
            break
        page += 1


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda job: job("--refresh" in sys.argv), [english, japanese]))
