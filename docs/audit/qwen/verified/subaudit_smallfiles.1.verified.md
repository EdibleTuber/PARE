# Verified: recovery sweep over the seven small files (20 leads)

- Repo: PARE, `main`, HEAD `b84842c`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 147-line
  RETURN, exit 0, **645 seconds**.
- Leads: **20** across `pare/tui/panes/uart.py` (5), `pare/arcticbase.py` (4),
  `pare/protocol.py` (3), `pare/tools/read_vault_doc.py` (2),
  `pare/project_slug.py` (2), `pare/heartbeat.py` (2),
  `pare/commands/health.py` (2).
- Outcome: **two findings — W28 [Low] and W29 [Low] — and W27's fix shape
  improved.** 18 of 20 claims confirmed.

## CORRECTION ADDED AFTER THE FACT: THE WITHHOLDING ON THIS DISPATCH FAILED,
## AND THE FAULT WAS SYNTHESIS'S

W28 and W29 were filed and `mkctx.py` re-run **before** this brief was sent, so
`INDEX.md` — which every brief requires reading in full, with a `wc -l`
read-receipt — carried both findings as one-line headlines:

    88: **W28** [Low] — THE PANE-ACTIVITY MESSAGE EXPLAINS ITS OWN EXISTENCE
        WITH A LOCK THAT IS NOT ON THE THING IT N…
    89: **W29** [Low] — "THE SLUG AND THE CAPTURE STORE ALWAYS RESOLVE TO THE
        SAME PROJECT" IS TRUE OF THE TWO WALKS A…

Line 88 gives away W28 entirely. Line 89, truncated, still reads "is true of
the two walks a[nd false of their callers]" — the answer to the question this
brief asked blind. The reviewer's tool calls show it read `INDEX.md` and did
not open `W28.md` or `W29.md`; the titles were enough.

**Consequences for everything below.** Nothing in this dispatch counts as
independent confirmation. The "verdict right, reasoning false" result on the
slug invariant is better explained as confabulated support for a leaked
conclusion than as insight. The findings remain synthesis's own, measured
against source before the dispatch. Rule 47 now forbids the ordering that
caused this: dispatch first, regenerate after.

## The reviewer's STRUCTURED answers vs its VERDICTS — one half survives the
## correction above

**Q1, where the sub-answers proved the finding and the verdict denied it. THIS
HALF SURVIVES THE LEAKAGE**, because the headline leaked here too and the
verdict was still wrong — leakage cannot explain answering "yes" against your
own evidence, so only the decomposition saved it.** The
brief tried to withhold W28 and asked, in four parts, what the flock locks, under what
condition, what its failure message excludes, and whether the TUI opens the
store. It answered all four correctly and independently:

    (a) locks file: `daemon.lock` inside `.pare/` (capture_store.py:84)
    (b) only when is_project == True (:67); never taken for XDG fallback
    (c) excludes: other PARE daemons ("another PARE daemon holds ...
        refusing to share a capture store" :90-92)
    (d) TUI opens store: no

Those three facts ARE W28: the lock is not on the store, it is not taken for a
non-project store, and it was built to exclude a second daemon rather than the
TUI. It then wrote **"stated reason is the real mechanism: yes"** — a verdict
its own evidence refutes, and against a brief that said in terms "a conclusion
that is correct for a wrong stated reason is a finding, so judge the REASON".

**Q2, where the verdict was right and the reasoning was false — and where the
leak most likely did the work.** It answered "always survives: **no**", which
is correct and is also what `INDEX.md` line 89 told it, and argued it from
"`_active_slug` catches the exception, which is a defensive workaround". **`_active_slug` never
calls `resolve_project_slug`** — it calls `read_or_create_slug` directly with
no marker walk, which is precisely W27's defect, so no such exception is ever
raised or caught. The stated mechanism does not exist.

Synthesis then checked the thing the answer gestured at — caller behaviour —
and found **W29**: the two walks are textually identical, but all three slug
callers pass `config.project_marker or ".pare"` while `CaptureStoreManager`
(`pare/agent.py:195`) passes the field RAW, 385 lines from `:581` in the same
file. Both falsy values the field declares then diverge, and `""` diverges
spectacularly because `Path('/tmp') / ''` **is** `Path('/tmp')` (verified by
running it), so the store lands at `<cwd>/capture.db` with `is_project=True`
and writes a `.gitignore` and a lock into the cwd.

**So the rule is not "the reviewer was wrong".** In both cases the decomposed
part of the answer carried the truth and the one-line verdict did not. Rule 45.

## W27's fix shape improved, which is the sweep's quietest win

`pare/project_slug.py:129-148` `resolve_project_slug` already encodes the
invariant W27 is about: it does the marker walk and **raises `NoProjectError`**
(`:145-148`) rather than deriving anything, and its docstring states the
consequence of disagreement. The invariant holds *because the slug path refuses
to guess* — exactly the property `_active_slug` discards. Since `_active_slug`
already wraps its body in `except Exception → None`, routing through
`resolve_project_slug` restores the documented contract with no new error
handling. W27's row now prefers that to its original suggestion.

## The 18 confirmed, with the three mechanisms worth stating

- **`uart.py:76-79` is a spoofing defence BY CONSTRUCTION, and it holds.**
  Markers are carried as `(text, is_marker)` pairs (`:74-75`) "rather than
  recognised by pattern-matching the string later", the style is applied "solely
  because of its `is_marker` flag" (`:35-36`), and device text is appended with
  the flag hardcoded false — `:260` `self._append(line, False)`. A hostile board
  controls the bytes and not the flag, so it cannot forge marker styling. The
  reviewer reached the same line and the same verdict independently.
- **`arcticbase.py:14-15` holds, and the file argues its own shape correctly.**
  `PUBLISHABLE_KINDS = frozenset({"md", "file"})` (`:36`), enforced in
  `_check_publishable` (`:131` `if kind not in PUBLISHABLE_KINDS:`), and
  `publish_report` takes no `kind` parameter. `:33-35` states why an allowlist
  beats naming the dangerous kinds — "a [denylist] that names the dangerous
  kinds is weaker than one that names what we publish."
- **`read_vault_doc.py:5-6`'s "no local filesystem access" holds absolutely**: a
  grep of the file for `open(`, `Path(`, `os.`, `pathlib`, `read_text` and
  `.exists` returns nothing at all.
- `protocol.py:22-23`'s cursor claim is confirmed from OUTSIDE the file, as its
  `cannot_tell_from_this_file` verdict implied: `uart.py:393` is
  `await self._log_activity("sent", data, self.cursor, self.cursor)` — the same
  value for both bounds.
- `heartbeat.py:25-26` is confirmed from the caller: `pare/agent.py:317-319`
  runs `await asyncio.to_thread(self._heartbeat.beat, ...)`.
- `protocol.py:17-18`'s cross-file citation `pare/capture_store.py:59-69` is
  **accurate** — `:59` opens the resolution and `:69` is the `_take_lock` call,
  so the range brackets what it points at. Recorded because this register holds
  four findings about citations that do not, and the accurate one in the middle
  of an otherwise false sentence is the sweep's sharpest irony.
- `uart.py:15-16`, `:135-136`, `:215`, `arcticbase.py:9-10`, `:23-24`, `:206`,
  `read_vault_doc.py:22-23`, `project_slug.py:135`, `health.py:49-51`, `:82-84`
  — all confirmed against quoted source.

## Not claimed

Whether ArcticBase's PUT genuinely is the size control (`arcticbase.py:23-24`)
— that is server-side in another repo and was not read. Whether
`project_marker` can be set to `None` through the environment as opposed to in
code; `""` is clearly reachable that way and is the worse case regardless.
