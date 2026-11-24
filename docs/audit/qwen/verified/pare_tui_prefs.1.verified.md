# Verified: pare_tui_prefs p2(8)+p3(1)+p4(9)+p5(4) (task 1/1)

(p1 for this file is `{"none": true}` — zero leads.
 Synthesis-persisted after re-adjudication: the subagent's write
 tool was DENIED — 20th denied write of the audit (20 denied vs
 4 non-denied) — and it returned the full report in RETURN; this
 file records that adjudication, re-verified by synthesis's own
 full re-read of the 90-line source (every in-file cite re-checked
 against the tree at HEAD 53a63f8, code-identical to the cited
 base). No subagent ruling was flipped. The RETURN's "Ruled out:
 21 leads" / "All 21 leads are ruled out" is a miscount — the
 report body actually covers all 22 leads (18 Ruled-out lines
 plus the 4 p5 consistent claims, which the subagent parked in
 its Notes); the 4 p5 entries are moved into Ruled-out below per
 house style. 19th recorded RETURN miscount.
 established_context.md wc -l 3107 confirmed in the RETURN as the
 brief required. p5 raw tallies consistent=4 contradicted=0
 cannot_tell=0 match the RETURN and the kept jsonl exactly.)

## Ruled out

p2-A:35 — FileNotFoundError silently returns None; missing file is documented design for a preferences config
p2-A:37 — OSError/UnicodeDecodeError caught with logger.warning then None; documented "unreadable" fallback
p2-A:42 — json.JSONDecodeError caught with logger.warning then None; documented "corrupt" fallback
p2-A:81 — BaseException in save_theme inner block cleans up temp file then re-raises; no error hiding
p2-A:84 — OSError swallow on os.unlink(tmp) is minor cleanup only; outer BaseException re-raises so the save failure still propagates
p2-A:87 — OSError caught with logger.warning and return False; matches docstring "Returns False, with a warning, on any failure."
p2-B:1 — mislabeled: line 1 is the module docstring, not an await; no async code exists in this file
p2-C:1 — mislabeled: line 1 is the module docstring, not task creation
p3:72 — `data["theme"] = theme` operates on a local dict (`data = _read(path) or {}`); no concurrent readers, no awaits, purely synchronous save
p4:25 — `kind` mislabeled as env_read; `env` is a Mapping[str, str] parameter, not os.environ; local dict lookup (instance #20 of the p4 over-label family)
p4:34 — read_text guarded by try/except :33–:39; failure returns None with warning
p4:74 — mkdir inside outer try/except OSError :73–:89; failure returns False with warning
p4:75 — mkstemp inside outer try/except OSError; failure returns False with warning
p4:77 — os.fdopen inside outer try/except OSError and inner try/except BaseException; failure handled
p4:78 — json.dump inside inner try/except BaseException; failure triggers cleanup and re-raise
p4:79 — fh.write inside inner try/except BaseException; failure triggers cleanup and re-raise
p4:80 — os.replace inside inner try/except BaseException; failure triggers cleanup and re-raise
p4:83 — os.unlink is the cleanup handler inside BaseException; its own OSError swallowed (minor cleanup only)
p5:3 — consistent: load_theme extracts only "theme"; save_theme preserves other keys
p5:32 — consistent: _read warns at :38 and :43 for unreadable/corrupt
p5:68 — consistent: :71 reads existing data, :72 sets only "theme", full dict written
p5:70 — consistent in substance: OSError paths return False with warning; inner `except BaseException` re-raises non-OSError, but json.loads output is always serializable so the docstring is practically accurate (note the nuance in Notes)

## Notes

- p2-B:1 and p2-C:1 are mislabeled leads: both quote the line-1 module docstring. The file contains no async code at all (no `await`, `async def`, `create_task`, or `asyncio` — grep = 0, confirmed by full re-read), so the p2-B (await) and p2-C (task-creation) classes have nothing here.
- p4:25 `kind: "env_read"` is an over-label: `env` is the `Mapping[str, str]` parameter of `default_tui_config_path` (:20), not `os.environ`; the effect is a local dict lookup. Instance #20 of the p4 over-label family (#19 was dispatch 32's read_vault_doc p4:46; this file never reads os.environ).
- p5 verdict tallies (RAW mechanical tallies over the kept jsonl): consistent=4, contradicted=0, cannot_tell=0 — matches the RETURN exactly.
- p5:70 nuance: the docstring "Returns False, with a warning, on any failure" (:70) holds for every reachable failure path. `data` is either `{}` or the output of `json.loads` (:41), so every value is JSON-serializable and `json.dump` (:78) cannot raise TypeError; the inner `except BaseException` (:81) unlinks the temp file and re-raises, and the outer `except OSError` (:87) converts the OSError arms (e.g. ENOSPC from :79) to warning + False. The only escape would be a non-OSError from the inner block, which is unreachable. Judged not a W finding: the in-repo comment is not falsified by a direct read (the W class requires that).
- Rejects: the p4 rejects file (4798 bytes / 81 not_json field-per-line fragments) reassembles 1:1 stream-order-identical (except the gate-stamped `file` field) with the 9 kept leads — no gap, no lost leads, no new leads. The p5 rejects file (6549 bytes / 90 not_json fragments) reassembles to 10 objects: the 4 kept leads (1:1 except `file`) plus 6 wrap-span extras — p5:5 (spans :3→:6), p5:6 (spans :5→:6), p5:23 (spans :23→:24), p5:31 (spans :31→:32), p5:55 (spans :55→:56), p5:69 (spans :68→:69) — each quote a true substring once the adjacent string literals are dequoted/joined (verified mechanically), all verdict "consistent". Not a verification gap, no lost leads, no new leads; left untouched for the step-8 manual p5-rejects review (dispatch-32 precedent). p1/p2/p3 rejects files 0 bytes.
- No previously adjudicated findings exist for prefs.py in established_context.md.
- established_context.md wc -l: 3107 (confirmed in the RETURN per the brief requirement).
