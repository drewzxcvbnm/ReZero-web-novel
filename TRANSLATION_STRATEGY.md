# Translation strategy for Sol and Astra

Use **Sol to revise every passage**, a **fresh Sol to check every passage**, and **Astra to resolve difficult readings and audit a sample**. Keep the full Japanese comparison in both Sol passes. Save Astra tokens by sending it the passages that need judgment and returning only the corrections it needs to make.

This is a pilot workflow. See [TRANSLATION_HANDOFF.md](TRANSLATION_HANDOFF.md) for reading order, editorial conventions, permissions and final checks. This guide grants no editing permissions. Use the workflow when the user requests delegation and a draft. For a read-only review, have agents report findings only and leave the library untouched.

## Run one chapter

### 1. Prepare the inputs

Check `git status --short`, `git diff` and `git diff --cached` for existing work. Resolve the episode ID through [the index](library/index.json) and confirm the title and opening. Work from the **current English**. Consult WCT for comparison, especially where the working copy already differs.

Run this example from the repository root with the assigned episode ID. It creates a private scratch directory, saves the starting text and prints counts without loading the chapter into Astra’s conversation.

```sh
python3 - 638 <<'PY'
import json, sys, tempfile
from pathlib import Path

root = Path("library")
episode = int(sys.argv[1])
rows = json.loads((root / "index.json").read_text())["chapters"]
row = next(r for r in rows if r["id"] == episode and r.get("url"))
work = Path(tempfile.mkdtemp(prefix=f"rez-{episode}-"))
print(work, row["file"], row["title"])
for role in ("editor", "validator", "audit"):
    (work / role).mkdir()
for lang in ("english", "japanese", "original"):
    data = (root / lang / row["file"]).read_bytes()
    (work / f"{lang}.md").write_bytes(data)
    print(lang, len(data.decode().rstrip("\n").split("\n\n")), "blocks")
PY
```

Use one-based **E** numbers from the English snapshot, including illustrations, dividers and notes. Number Japanese blocks separately as **J**. Pair the story by content, checking dialogue and scene breaks for drift. Record splits, joins and unmatched material. For example, episode 638 has 421 English blocks and 418 Japanese blocks. E2–419 correspond to J1–418 there. Recheck alignment in every chapter.

Keep a short record per scene with the episode, E and J ranges, editor coverage, validator coverage, audit sample, open questions and final checks. Read in batches of roughly 60–85 blocks with enough overlap to follow the exchange. Keep each English block under one editor’s responsibility.

### 2. Give Sol the full editing pass

Use GPT-6.2 Sol at medium reasoning in a fresh conversation. Give it the scratch path, assigned ranges and the checklist below. Have it read the files directly and write the full proposed chapter to `editor/draft.md`. This keeps the rewrite out of Astra’s context. A separate short report goes in `editor/notes.md`.

> Compare the entire assigned English text with the Japanese, including the ending. Consult the WCT original for existing choices. Apply the checklist below. Keep good lines and revise awkward or inaccurate ones. Preserve the order and count of blocks. Write only in your editor directory. Record coverage, alignment exceptions, ambiguous readings, proposed speaker changes and references to earlier scenes. For each changed attribution or callback, give the E number, Japanese cue and what changed. Return only file paths, coverage and unresolved questions.

**Checklist for both Sol passes**

- Track who speaks, acts, perceives, receives help or suffers harm. Check omitted subjects, pronouns, negatives, conditions, timing, degree, certainty, reported speech, idioms, omissions and additions.
- Check every speaker label against nearby reactions, diction, forms of address and politeness. Read beyond the quote. Preserve deliberate ambiguity and `???` where appropriate.
- Check repeated lines, aliases, titles, terminology, viewpoint, jokes and footnotes against their context. Mark remembered events even when the new sentence reads smoothly.
- Read for natural English. Watch literal phrasing, awkward gestures, vague subjects, crowded transitions and repeated qualifiers. Keep deliberate repetition, fragments, rhythm, dialect and verbal tics. Never assign word reduction quotas.
- Preserve `Speaker: [dialogue]`, honorifics, emphasis, long dashes, silence, illustrations, links, notes, markers, credits and scene breaks.

### 3. Ask a second Sol to validate independently

Start a fresh Sol at medium reasoning without inherited conversation history. Supply the Japanese, the proposed draft and the same checklist. Withhold the editor’s explanations and any earlier reports until the validator has recorded its own findings.

> Read every Japanese passage and its proposed English rendering. Look for fluent errors as well as clumsy prose. Independently identify speakers and references to past events. Then compare the draft with the starting English for introduced errors, especially changes in who did what to whom, where and when. Write findings only to your validator directory. Give one row per issue and list callbacks separately, including those you think are correct. Finish with the actual E and J ranges checked, alignment exceptions and remaining doubts. Report zero findings explicitly if appropriate. Do not rewrite the chapter.

Use a compact report. Include all material issues. Separate optional prose suggestions from changes in meaning.

```text
episode | E range | J range | meaning/speaker/continuity/prose | confidence | JP cue | problem | proposed fix
```

### 4. Select what Astra sees

Use a local comparison of the starting English and draft to collect changed speaker labels, brackets, emphasis, note markers, links, dividers and character markers such as `~`. Check for missing, empty, duplicated or reordered blocks and unusually large cuts. Resolve structural failures before relying on E numbers. Keep the detailed comparison in scratch.

Build a deduplicated list for Astra from three sources.

1. **Findings.** Include both agents’ doubts, validator findings, changed speaker labels and unexplained differences from the mechanical checks.
2. **Continuity.** Combine both agents’ callback lists. Check every changed attribution and every retelling that changes an actor, place, cause, timing or outcome. Search local Japanese for the earlier event or repeated phrase and include the relevant passage. Agreement between agents is weak evidence when both infer the same omitted subject.
3. **Blind sample.** Draw from the remaining story blocks, including unchanged English. Start with five per scene of about 90 blocks. Select before reading the candidates and record the IDs. In Python, initialize `rng = random.Random(episode)` once per chapter using the integer episode ID. For each scene in order, use `rng.sample(sorted(eligible), min(5, len(eligible)))` where `eligible` is the set of unflagged story E numbers outside the continuity checks.

For each selected block, send the E and J numbers, Japanese, proposed English and the question to resolve. Leave sample items unannotated. Include the starting English when a change is in dispute. Add neighboring lines, WCT or the earlier scene when needed to establish the reading. Merge overlapping passages. Keep the rest of the draft on disk.

> Check the Japanese independently before accepting a suggested fix. For each issue, return the E number and a decision to keep, replace or investigate. Give exact replacement text only where necessary. Explain consequential or uncertain readings briefly. Request more context whenever the available lines leave the speaker, referent or intended effect unclear.

**Expand review if a blind sample reveals a meaning error.** Read the whole affected scene against Japanese and check other instances of the same pattern. If errors recur across scenes or alignment remains unreliable, have Astra review the full chapter. Record unresolved interpretations in the handoff.

### 5. Apply and verify

The lead editor applies approved corrections to the scratch draft. Confirm the working English still matches the starting snapshot before copying over the assigned chapter. If it changed, reconcile the intervening edits first. Keep Japanese and WCT untouched. If the user specifically authorized agents to edit library files directly, follow the handoff’s full diff review rule and include that extra reading in the cost estimate.

Run the [working-copy checks](TRANSLATION_HANDOFF.md#verify-the-working-copies) with the assigned episode bounds. Check changed labels, voice markers, notes and emphasis again. Inspect the opening, middle and ending in `./read`, including Japanese and the original English toggle when available. Record coverage, uncertainties and any unfinished work. Update progress only for chapters actually completed. Keep user-facing reports spoiler-free.

## Evidence and limits

The pilot used **Arc 8, Chapter 22 (episode 638)**. In a blind review of the original chapter, Astra recorded 15 reference issues before opening the reports. Sol identified 9, Terra 7 plus one partial finding, and Luna 0. Sol and Terra together identified 10. The reports were capped and the reference set reflected one reader’s judgment. These counts measure overlap with that list.

In a separate editing trial on **E119–210**, Sol addressed the core of all five reference issues in the scene. The second Sol raised six points, including optional refinements. Terra raised none. A mechanical comparison caught three missing `~` marks. Both validators missed a likely change in who or what suffered damage at E129. The earlier Japanese in episode 582 helped resolve it. That miss motivates the separate continuity check.

| Workflow for the 92-block scene | Astra input + output tokens | Estimated cost across models |
| --- | ---: | ---: |
| Astra alone, modeled baseline | 8,606 | $0.1554 |
| Two Sol passes + focused Astra review | 2,145 | $0.0795 |
| Two Sol passes + broader Astra review | 4,712 | $0.1000 |

The focused estimate saves about **75% of Astra’s visible tokens and 49% of total visible-text cost**. Total tokens across models increased. The estimate used the supplied prices per million input/output tokens of $8/$40 for Astra and $2/$10 for Sol. It assumes Astra would produce a rewrite as long as Sol’s. The audit packets were simulated after the full review had already exposed the callback. These figures exclude hidden reasoning, caching, repeated reads and agent overhead.

For the next trial, choose dialogue, action and narration in advance. Freeze the proposed edits, flags and sample before an independent full review. Track missed meaning errors, newly introduced errors, speaker mistakes, voice losses and how often Astra needed more context. Record each model’s input and output separately and use billed usage when available. Report independent evaluation costs separately from routine editing costs. Compare savings only alongside the errors that survived the workflow.
