# Re:Zero local reader

Run `./read` from this folder to open the reader in your browser. Keep that terminal open while reading. Press Ctrl+C to stop the server. For a terminal-only start use `python3 reader.py` and visit [the reader](http://127.0.0.1:7270/).

The server is open to other devices on your network: give them the network address it prints, such as `http://192.168.x.x:7270/`. To keep it to this computer only, start it with `./read --local` (or `python3 reader.py --local`). Each visitor's progress, bookmarks and settings stay in their own browser. The reader has no write endpoints, so visitors cannot change your files. Anyone who can reach the port can read the library, so only share on networks you trust. The reader loads its fonts, text, illustrations and clips locally. The source and credit links open outside sites when clicked. The reader stores progress, bookmarks and preferences in this browser's local storage. Use the same browser profile and URL to resume.

## Reading

- **C** opens the chapter list. Search within the selected arc or switch to All arcs. The default order follows the English indexes and skips Japanese-only episodes. Use the checkbox to include those episodes.
- **←** and **→** move between chapters. The bottom slider jumps within a chapter.
- **B** bookmarks a chapter. Open Saved in the chapter list to return to bookmarks.
- **A** opens the reading settings. Choose a theme, font, size, line spacing and text width. You can also hide the artwork. Click an illustration to enlarge it.
- **J** opens the matching Japanese chapter alongside the English text, or over it on small screens. Follow English estimates the position between matching scene breaks, falling back to overall text progress when the breaks differ. Uncheck it for independent scrolling.
- **ⓘ** opens the chapter's sources, credits and local file paths. After editing a translation, use the button here to switch between the original and your edits. Refresh to reload changes.
- **Esc** closes an open dialog or reference.
