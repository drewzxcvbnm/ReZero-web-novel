# Re:Zero local reader

Run `./read` from this folder to open the reader in your browser. Keep that terminal open while reading. Press Ctrl+C to stop the server. For a terminal-only start use `python3 reader.py` and visit [the reader](http://127.0.0.1:7270/).

By default the server listens only on this computer. To let other devices on your network read along, start it with `./read --share` (or `python3 reader.py --share`) and give them the network address it prints, such as `http://192.168.x.x:7270/`. Each visitor's progress, bookmarks and settings stay in their own browser. The reader has no write endpoints, so visitors cannot change your files. Anyone who can reach the port can read the library, so only share on networks you trust. The reader loads its fonts, text, illustrations and clips locally. The source and credit links open outside sites when clicked. The reader stores progress, bookmarks and preferences in this browser's local storage. Use the same browser profile and URL to resume.

## Reading

- **C** opens the chapter list. Search within the selected arc or switch to All arcs. The default order follows the English indexes and skips Japanese-only episodes. Use the checkbox to include those episodes.
- **←** and **→** move between chapters. The bottom slider jumps within a chapter.
- **B** bookmarks a chapter. Open Saved in the chapter list to return to bookmarks.
- **A** opens the reading settings. Choose a theme, font, size, line spacing and text width. You can also hide the artwork. Click an illustration to enlarge it.
- **J** opens the matching Japanese chapter alongside the English text, or over it on small screens. Follow English estimates the position between matching scene breaks, falling back to overall text progress when the breaks differ. Uncheck it for independent scrolling.
- **ⓘ** opens the chapter's sources, credits and local file paths. After editing a translation, use the button here to switch between the original and your edits. Refresh to reload changes.
- **Esc** closes an open dialog or reference.

## Editing and backup

See the [translation handoff](TRANSLATION_HANDOFF.md) for completed chapters, where to resume, and how to check edits against the Japanese.

Edit the UTF-8 Markdown files in `library/english/`. For example, [Arc 7 Chapter 1](library/english/arc-07/498.md) matches [Japanese episode 498](library/japanese/arc-07/498.md) and [the WCT original](library/original/arc-07/498.md). The number identifies the Japanese episode. It can differ from the chapter number because the series contains interludes, alternate chapters and extras. Leave a blank line between paragraphs. Keep relative image links intact.

The reader renders Markdown when a chapter opens. HTML is disabled. There is no database or build step for edits. Git tracks the chapter files and source snapshots. Review `git status --short` before committing and back up the entire `library/` directory, especially `library/english/`.

## Updating

The Python packages in `requirements.txt` and the curl command are already available on this machine. Only markdown-it-py is needed for reading. For a new environment use Python 3.11 or later and install the requirements in a virtual environment.

Run these commands in order to look for new entries in Arcs 7–10.

```sh
python3 fetch.py --refresh
python3 images.py
python3 build.py
python3 verify.py
```

The downloader refreshes the indexes and fills in missing pages, keeping existing chapter snapshots. Interrupted downloads can resume with `python3 fetch.py`. A rebuild preserves English files that differ from their last generated original. The builder checks chapter labels against the Japanese index. If a site changes ordering or structure, inspect any reported mismatches before relying on an update. The importer currently recognizes Arcs 7 through 10.

- `data/cache/` holds raw source HTML including the original notes and formatting. Avoid opening raw pages for offline reading because they can contain scripts and remote assets.
- `data/images.json` records the source URL, dimensions and filename of each downloaded illustration, including five archived images. The two embedded clips have separate local posters.
- `library/index.json` maps chapters to paths, source URLs and credits. `data/audit.txt` previews each English chapter's opening.
- `verify.py` compares letters and numbers from rendered Markdown and credits against the original pages, verifies episode titles and checks local image references and file integrity. It does not assess translation quality. `browser_check.py` is an optional browser smoke test requiring Playwright, Chromium and the running server.

## Sources

Original novel by Tappei Nagatsuki on [Shōsetsuka ni Narō](https://ncode.syosetu.com/n2267be/). English chapters and illustration credits come from Witch Cult Translations [Arc 7](https://witchculttranslation.com/arc-7/), [Arc 8](https://witchculttranslation.com/arc-8/), [Arc 9](https://witchculttranslation.com/arc-9/) and [Arc 10](https://witchculttranslation.com/arc-10/). Chapter credits distinguish human translations from edited machine translations where supplied.
