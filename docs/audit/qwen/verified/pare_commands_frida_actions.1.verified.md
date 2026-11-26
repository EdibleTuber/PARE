# Verified: pare/commands/frida_actions.py — dispatch 46

- Repo: PARE, branch `main`, HEAD `b75f283`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 104-line RETURN,
  exit 0. `carry_context.md` measured 1048 — correct.
- Leads: 6 (3 p5 at `:17`/`:35`/`:56` + 3 hand-transcribed p4 at `:24`/`:45`/`:63`).
- **FIRST LAUNCH HUNG.** Relaunched; see "Dispatch mechanics" below.

## Outcome

**Zero findings.** All 6 leads ruled out. The reviewer filed three `[Q][Low]`
findings; synthesis REFUTED all three as classification errors. One correction to
an existing finding (X6) came out of checking the reviewer's citations.

## The three filings are refuted — they are inventory facts, not defects

F1/F2/F3 are "External HTTP effect at `Select.run`/`Attach.run`/`Detach.run`". Every
fact in them is correct, and each one's own body ends:

> "Failure is handled by `data.get("error")` at :25 ... Nothing beyond W5 is wrong at
> this site."

A finding whose body says nothing is wrong is not a finding. These are the three
hand-transcribed p4 leads being CONFIRMED — genuine external effects, each correctly
guarded. That is a ruled-out outcome.

Verified independently against the repo, all exact:

- `frida_actions.py:24` `data = await _frida.call(ctx, "select_device", {"device_id": device_id})`,
  guarded at `:25` `if data.get("error"):`
- `frida_actions.py:45` `data = await _frida.call(ctx, "attach", args)`, guarded at `:46`
- `frida_actions.py:63` `data = await _frida.call(ctx, "detach", {"session_id": session_id})`,
  guarded at `:64`
- `pare/commands/_frida.py:48` `result = await ctx.agent.tool_pool.call_tool(WORKER, tool, args or {}, ctx=ctx, capture=False)`
- `workers.yaml:63` `endpoint: http://100.68.47.23:9101/mcp`
- The residual risk at all three sites is W5, already filed
  (`_frida.py:36-39` docstring vs `:52` `json.loads` guarded only by
  `except (json.JSONDecodeError, ValueError)` at `:53`). Correctly not re-filed as new.

**The reviewer's own tally is self-contradictory**, which is the tell: its summary
lists the three under "Confirmed" and in the same breath writes
"Ruled out: 6 leads (3 p5 consistent/true claims + 3 p4 hand-transcribed confirmed as
findings …)". Six leads cannot be ruled out while three of them are findings. First
counting issue in five dispatches.

**Synthesis invited this, and it is the same brief defect as dispatch 48.** The brief
said "p4 `{"none": true}` is WRONG here, for the third time" and then listed the three
sites as established HTTP effects. Framing an inventory correction as the dispatch's
headline makes it read as a finding in waiting. At dispatch 48 the same shape produced
a reviewer filing p4's label defect as `[D][Low]`. The brief should state an inventory
correction as SETTLED CONTEXT with "this is not a finding and must not be filed as
one", not as a discovery.

## Accepted

**Q-B — `:56`'s "tear down its state" is TRUE, and the reviewer did not take the
shortcut.** This was the dispatch's risk: dispatch 43 established a reviewer error
class where a claim about a worker's behaviour is answered from the PARE side alone.
This reviewer followed the chain into `/mnt/secondary/projects/pare-frida-mcp` and
read it. Re-verified by synthesis:

- `tools.py:130-138` `detach` → `MANAGER.detach(sid)` at `:133`
- `core/sessions.py:115-129` `detach`: `s = self._sessions.pop(session_id)` at `:122`,
  `fs.detach()` inside `try/except Exception: pass` at `:124-128`, `s.flush()` at `:129`
- The worker's own docstring `sessions.py:118-120` says "If the underlying
  frida.Session is already dead (USB drop), the detach() call may throw — we swallow
  it and tear down our own state regardless."

The p5 verdict `cannot_tell_from_this_file` is a scope artifact of the extractor's
within-file boundary, not genuine uncertainty. Claim consistent.

**Q-C — no validation gap.** `Select` (`:20`) and `Detach` (`:59`) use
`raw_args.strip()` plus an empty check; `Attach` (`:38`) uses `raw_args.split()` plus
`parts[0]`/`parts[1]`. `split()` cannot yield an empty first element, so `Attach` has
no hole that the other two close.

## Accepted conclusion, corrected reasoning — Q-A

The reviewer ruled out the None-rendering path on this basis:

> "worker `_ok()` always includes these keys in success responses, so this defect is
> not reachable."

`_ok` makes no such guarantee. It is
`def _ok(summary: str, **extra: Any) -> str: return json.dumps({"summary": summary, **extra})`
(`pare-frida-mcp/src/pare_frida_mcp/tools.py:26-29`) — it guarantees `summary` and
nothing else. That is a claim read off a helper's shape, which the standing rules
forbid.

The conclusion survives, because the guarantee is at the three CALL SITES, and
synthesis checked each:

| PARE reads | worker passes | where |
|---|---|---|
| `:29` `name`, `id`, `type` | `_ok(f"selected {d.name}", id=d.id, name=d.name, type=d.type)` | `tools.py:63` |
| `:50` `name`, `pid`, `session_id` | `_ok(..., session_id=existing, pid=pid, name=es.name, reused=True)` **and** `_ok(..., session_id=sid, pid=pid, name=name, reused=False)` | `tools.py:117-118`, `:124-125` |
| `:67` `session_id` | `_ok(f"detached {sid}", session_id=sid)` | `tools.py:133` |

`attach` has TWO success paths (live-session reuse and fresh attach) and both pass all
three keys — the reviewer's reasoning would not have caught it if one had not. Not
reachable on any success path. Not a finding.

## Correction to an existing finding — X6's citations are wrong

Found only because the reviewer cited X6 as "unsanitized ResponseMessage at
`app.py:737`", which did not match this register's `:751`, so synthesis read the file.
Both were wrong in different ways.

Actual structure of `pare/tui/app.py`:

| line | what it is |
|---|---|
| `:730` | `def _write_transcript(self, text)` — entry point |
| `:736` | `def _write_entry(self, content)` — **the chokepoint** |
| `:741` | `if isinstance(content, RichMarkdown):` |
| `:742` | `log.write(content, expand=True)` — **Markdown sink** |
| `:743-744` | `else:` / `log.write(content)` — **plain sink** |
| `:746` | `def _commit(self, entries)` — the caller |
| `:749` | `self._write_entry(RichMarkdown(entry.text))` — selects Markdown |
| `:751` | `self._write_entry(entry.text)` — selects plain |

X6 as filed says "Plain branch (`app.py:751`): `log.write(str)`". `:751` is in
`_commit` and contains no `log.write`; it is the caller that selects the plain path.
The plain sink is `:744`. X6's Where column also gives `:737` for `_write_entry`,
which is off by one — the `def` is `:736` and `:737` is the `try:`.

X6's SUBSTANCE is untouched: there is exactly one chokepoint, it has two sinks,
neither sanitises, and the fix — sanitise inside `_write_entry` — is correct and is
the right shape. But a reader following the coordinates lands in `_commit`, one
function past the place the fix belongs. Corrected in `findings.md`. X5's citations
were checked in the same pass and are correct.

## Ruled out (6 of 6)

| lead | why |
|---|---|
| p5:17 | `Select`'s description vs worker `select_device` (`tools.py:60-65`), which returns `id`/`name`/`type`. Consistent. |
| p5:35 | `Attach`'s description vs worker `attach` (`tools.py:95-121`), which handles both pid and name targets. Consistent. |
| p5:56 | "tear down its state" TRUE via the worker chain — see Q-B. The `cannot_tell` verdict is a scope artifact. |
| p4-hand:24 | Genuine HTTP effect, guarded at `:25`. Residual risk is W5. Inventory fact, not a defect. |
| p4-hand:45 | Genuine HTTP effect, guarded at `:46`. Residual risk is W5. Inventory fact, not a defect. |
| p4-hand:63 | Genuine HTTP effect, guarded at `:64`. Residual risk is W5. Inventory fact, not a defect. |

## Dispatch mechanics — the first launch hung for 6h32m

Recorded because it is the first hang of this audit and the signature is specific.

Launched 2026-11-25 18:44:13. Checked 2026-11-26 01:15: pid 1783144 alive, state
`Sl`, parked in `ep_poll`, **0.0% CPU**, **`d46_return.txt` 0 bytes with mtime equal
to launch time**, one open socket fd, and both of its connections to the egpu server
on `:8084` in **TIME_WAIT** with nothing established. Both llama-servers answered
`{"status":"ok"}`, and the concurrent dispatch 52 held a live socket to `:8081` and
was producing output, so this was not a server fault.

The discriminating measurement is zero bytes written. `opencode run` streams to
stdout — dispatch 51 had 34 KB on disk before it exited — so an empty file after six
hours is not buffering. Stopped and relaunched; the relaunch completed in minutes.

Two things were checked before relaunching rather than assuming "unchanged brief":

1. **The brief's numbers had rotted.** It carried `HEAD 38699c8` and "confirm its
   length is 696 lines", both measured before the compaction boundary. Re-patched to
   `b75f283` / 1048 and both anchors re-grepped. Relaunching verbatim would have
   handed the reviewer two false facts.
2. **Its lead set did not need regenerating** despite `mkbrief.py` having been fixed
   in the interim. `p5_claims__pare_commands_frida_actions.rejects.jsonl` holds 27
   lines, all `not_json`, and `reflow.reassemble` turns them into exactly the 3
   accepted leads (`:17`/`:35`/`:56`) — a verbatim duplicate, 0 new, 0 `other`. No
   `quote_mismatch` rows exist for this file, so the pre-fix brief was already complete.
