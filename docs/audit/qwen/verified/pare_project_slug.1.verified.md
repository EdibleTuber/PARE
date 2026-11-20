# Verified: pare/project_slug p2+p4+p5 (task 1/1)

## Ruled out

### p2 A (exception/finally clause)

- p2 A:101 — FileExistsError handler correctly re-reads existing file; raises InvalidStoredSlugError only if the file is unreadable (None) — intentional per comment at :98–99.
- p2 A:116 — FileNotFoundError handler correctly returns None for absent file; only FileNotFoundError is caught, all other OS errors propagate as intended.

### p4 (external effect)

- p4:100 — O_EXCL open is guarded by try/except FileExistsError at :101; failure is handled here.
- p4:108 — Unhandled write is correct: failure is a system-level error (disk full, etc.) that should propagate for a critical metadata file; the slug is deterministic so retries are safe.
- p4:115 — File read is guarded by try/except FileNotFoundError at :116; other OS errors (PermissionError, etc.) correctly propagate.
- p4:143 — Path.is_dir() is robust, returns False on most errors; a real OS failure would be a serious issue that should propagate.

### p5 (doc-vs-code claim)

- p5:12 — consistent; derive_slug called only when stored is None (line 91–92), so slug is written once and never re-derived.
- p5:13 — consistent; _read_stored at line 90 returns early if stored is not None.
- p5:15 — cannot_tell_from_this_file; about agent_core's resolve_capture_db fallback behavior.
- p5:16 — cannot_tell_from_this_file; about consequence of deriving slug from non-project path.
- p5:17 — consistent; raise NoProjectError at line 145 confirms absence of .pare/ is an error.
- p5:18 — consistent; same evidence as p5:17 — no default is provided.
- p5:30 — consistent; pattern at line 38 uses \A and \Z.
- p5:31 — cannot_tell_from_this_file; about Python re.match semantics.
- p5:32 — consistent; line 38 shows \Z not $.
- p5:33 — cannot_tell_from_this_file; about Python $ anchor semantics with trailing newlines.
- p5:35 — cannot_tell_from_this_file; about Python re.IGNORECASE Unicode matching behavior.
- p5:36 — cannot_tell_from_this_file; about cross-file agreement with agent_core's byte-level rule.
- p5:46 (base class) — consistent; NoProjectError at :49 and InvalidStoredSlugError at :53 both subclass ProjectSlugError at :45.
- p5:46 (NoProjectError) — consistent; NoProjectError is a subclass of ProjectSlugError.
- p5:46 (InvalidStoredSlugError) — consistent; InvalidStoredSlugError is a subclass of ProjectSlugError.
- p5:50 (NoProjectError) — consistent; raised at line 145 with message "cwd is not inside a project".
- p5:50 (never default) — consistent; raises, never resolves to a default.
- p5:54 — consistent; raised at line 123 with message referencing "ArcticBase would reject".
- p5:58 (reduces) — consistent; _sanitize at lines 59–62 produces only [a-z0-9_-] chars.
- p5:58 (empty string) — consistent; line 62's leading cleanup can produce empty string from all-non-slug input.
- p5:66 (no filesystem writes) — consistent; derive_slug uses only Path.resolve(), hashlib.sha256(), string ops, regex.
- p5:66 (derives from root) — consistent; line 74 hashes the resolved path.
- p5:68 (hash distinguishes) — consistent; line 74 hashes the full resolved path, not just basename.
- p5:69 — cannot_tell_from_this_file; about consequence of not having hash suffix.
- p5:78 — consistent; slug is constructed from _sanitize output (slug alphabet) + hex hash; always matches pattern.
- p5:79 — cannot_tell_from_this_file; about ArcticBase reject behavior at publish time.
- p5:86 (returns slug) — consistent; returns stored or derived slug at lines 92/106/109.
- p5:86 (derives on first use) — consistent; line 94 calls derive_slug when stored is None.
- p5:86 (stores on first use) — consistent; lines 107–108 write slug to file.
- p5:96 — consistent; O_EXCL at line 100 ensures atomic creation.
- p5:97 (same slug) — consistent; derive_slug is deterministic (line 74).
- p5:97 (losing race harmless) — consistent; FileExistsError handler at :101–106 returns existing.
- p5:98 (hand-chosen not harmless) — consistent; comment at :98–99 and re-read at :102 catch this.
- p5:99 — consistent; re-read at line 102 via _read_stored catches hand-chosen slug.
- p5:113 (returns slug) — consistent; returns stored at line 126.
- p5:113 (returns None if absent) — consistent; returns None at line 117.
- p5:113 (raises if invalid) — consistent; raises InvalidStoredSlugError at line 123.
- p5:120 — cannot_tell_from_this_file; about consequence of repairing the slug.
- p5:121 — cannot_tell_from_this_file; about publishing findings to wrong project.
- p5:131 — consistent; line 144 returns slug via read_or_create_slug.
- p5:133 (mirrors resolve_capture_db) — cannot_tell_from_this_file; about cross-file behavior in agent_core.
- p5:133 ($HOME ceiling) — consistent; line 141 checks d == home_resolved.
- p5:134 (filesystem-root stop) — consistent; line 141 checks d == d.parent.

## Notes

- p5 rejects file: 2 quote_mismatch rows at source lines 134–135 (docstring-tail fragments of the resolve_project_slug docstring). Their claim families (slug/capture-store same-project resolution; the disagreement consequence) are covered by the kept rows at p5 lines 41–43 (source :133–134) plus the in-file substance. Not lost leads.
- p2 part-B/C leads: None present for this file.
- p5 verdict counts: consistent=32, contradicted=0, cannot_tell_from_this_file=11.
- All 4 p4 external effects are either guarded (p4:100, p4:115) or correctly unguarded (p4:108, p4:143).
- All 2 p2 A exception handlers are correct and intentional.

Report written: yes
Confirmed: (none)
Ruled out: 6 leads (report has reasons)
p5 verdicts seen: consistent=32 contradicted=0 cannot_tell=11
Quote/schema mismatches: p5 rejects 2 rows (lines 134-135, quote_mismatch/docstring-tail)
Unverifiable: none
