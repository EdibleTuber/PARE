# Verified: pare/tui/widgets/approval.py — dispatch 51

- Repo: PARE, branch `main`, HEAD `4b34c56` (verified by synthesis this session).
- Reviewer: `reviewer` / `local/Qwen3.8-27B-UD-Q6_K` (main slot), 563-line RETURN, exit 0.
- Leads: 11 (1 kept p5 + 10 recovered `quote_mismatch`). Ruled out: 11. Contradicted: 0.
- Brief questions: Q-A (versioned-dependency hazard class), Q-B (Textual non-blocking
  mechanism), Q-C (critical decision set + justification), Q-D (any path leaving the
  daemon waiting).
- Report write was DENIED to the reviewer (`edit: "*": deny`, by design); the report
  arrived in the RETURN, which is the integrity gate. This file is synthesis's
  re-adjudication, not a transcription.

## Outcome

One finding: **W9 [W][Low]**, merged from the reviewer's F1 + F2 and widened by
synthesis to a third file the reviewer's sweep could not see.

Zero findings against the file's behaviour. X1 (`:99`) and X4 (`:87`) were fenced off
as SETTLED in the brief and were correctly not re-filed.

## What the reviewer got right, re-verified against the repo

Every claim below was re-checked by synthesis against installed
`agent_core 1.13.0` (`.venv/lib/python3.12/site-packages/agent_core/`) and the PARE
tree. No disagreement.

- `risk_pool.py:409-414` is tool-discovery meta-commentary (`:410` "No `or {}` here,
  deliberately."), NOT the decision gate. The real gate is `risk_pool.py:513-521`.
- `risk_pool.py:481-482` is the artifact refusal string
  (`f"set artifact_drive_id in workers.yaml to "`), NOT the critical re-check. The
  real re-check is `risk_pool.py:586-587`.
- The SUBSTANCE of both docstring claims is TRUE: both success buttons sit behind
  `if not self.is_critical:` (`approval.py:105-109`), and the server-side conversion
  is real at `risk_pool.py:586-587`. Only the coordinates rot.
- The inlined `` `decision = DENIED` `` is a paraphrase, not a quote — `grep DENIED`
  in `risk_pool.py` returns 0 matches. Confirmed.
- F2's class sweep: `tests/test_tui_approval.py:14` cites `risk_pool.py:414`, which
  is now the meta-comment line; the condition it quotes
  (`if effective != "critical" and self.is_session_approved(...)`) is at `:514`.
  `tests/test_tui_approval.py:204` repeats the stale `:481-482`.
- Q-D: no path leaves the daemon waiting. Five routes walked, including the
  compose-exception route through `textual/message_pump.py:606-607` →
  `textual/app.py:3283` `_fatal_error()` → socket close → `daemon.py:144-147` cancels
  `owned_tasks` → `risk_pool.py:583-584` `finally: self._registry.discard(...)`.
  Worst case is bounded at `DEFAULT_APPROVAL_TIMEOUT_SECONDS = 120.0`
  (`tool_approval.py:17`, auto-deny at `:60`). NOT A-class. Accepted.
- Q-B: mechanism verified in installed Textual 8.2.8 — `push_screen` is a sync `def`
  returning `AwaitMount` (`textual/app.py:2895`, `:2967`), the mount is scheduled via
  `call_next` (`textual/app.py:2815`), `dismiss` fires `callback(result)` then
  `pop_screen()` (`textual/screen.py:2066-2067`), and `ResultCallback.__call__`
  schedules via `call_next` (`textual/screen.py:143`). Accepted.

## What synthesis added or corrected

### 1. Exact-when-written: PROVEN, not bracketed

The reviewer marked this UNVERIFIED ("no historical tree; git denied") and bracketed
it by CHANGELOG inference. Synthesis has git access to
`/mnt/secondary/projects/agent_core` and resolved it directly.

`approval.py` was created at PARE `e89b141` (2026-09-18), whose `pyproject.toml:11`
pinned `agent_core@v1.10.0`. At that tag:

| cite | v1.10.0 | v1.11.0 | v1.12.0 |
|---|---|---|---|
| `risk_pool.py:409-414` | **exact decision gate** (`:413` `if effective in ("high","critical"):`) | exact | broken — discovery `logger.warning` |
| `risk_pool.py:481-482` | **exact critical re-check**, verbatim both lines | exact | broken — `gate_override` assignment |
| `risk_pool.py:414` (test) | **exact** `if effective != "critical" and self.is_session_approved(...)` | exact | broken |
| `agent.py:147` | **exact** `async def handle_other(...)` | exact | broken — `) -> AsyncIterator[object]:` |

So every stale cite was exact when written, held through v1.11.0, and broke at
v1.12.0. This is the rotting-literal class in its purest form.

### 2. A third file, missed by the reviewer's sweep — `pare/agent.py:515`

The reviewer swept `grep 'risk_pool\.py:[0-9]'` and reported "exactly 4 hits, all
stale". That is correct for `risk_pool.py` and it is the right instinct, but the
class is *cross-repo citations into agent_core*, not *citations into risk_pool.py*.
Synthesis widened the regex to `agent_core/[a-z_/]+\.py:[0-9]` plus the bare-filename
form and found a fifth stale cite in a file outside this dispatch:

`pare/agent.py:515` — "anything else falls through to the framework default
(`agent_core/agent.py:147`'s no-op)". At v1.13.0 `agent.py:147` is
`) -> AsyncIterator[object]:`, the signature tail of `handle_command`, which
`raise NotImplementedError`s. The real no-op `handle_other` is `def` at `:152`,
`pass` at `:161`. The cite now points at a method that is the OPPOSITE of a no-op.
Written at PARE `fef1576` (2026-09-18), pin v1.10.0, where `agent.py:147` WAS
`async def handle_other(...)` exactly.

### 3. The full agent_core citation census — 5 stale of 26, not "all"

Synthesis swept every citation into agent_core across `pare/`, `tests/`, `scripts/`
and `bench/` and checked each span against installed 1.13.0:

| target | cites | verdict |
|---|---|---|
| `workers/risk_pool.py:409-414`, `:481-482` ×2, `:414` | 4 | **STALE** |
| `agent.py:147` | 1 | **STALE** |
| `adapters/cli.py:31-46` ×3, `:64` ×2, `:64-75` ×2, `:115` ×2, `:118-146`, `:177-183` ×2, `:202-203` | 13 | exact |
| `client.py:53` ×3, `:57-63` ×2 | 5 | exact |
| `daemon.py:136`, `daemon.py:128-129` | 2 | exact |
| `runtime.py:55-58` | 1 | exact |

21 of 26 are still exact. The two files that moved (`risk_pool.py`, `agent.py`) took
every stale cite with them; `cli.py`, `client.py`, `daemon.py` and `runtime.py` did
not move at the cited spans. This matters for the fix: the defect is not "citations
into a dependency" as a practice, it is that nothing re-checks them when the pin moves.

### 4. Q-A — synthesis REVERSES the reviewer's conclusion

The reviewer argued the versioned-dependency hazard is **LESSER** than W8's, because
the pin is a git tag and "the normal break event is a single reviewable pin-bump
commit in PARE".

Synthesis found the commit. `49ba3bc` (2026-10-06, "build: require agent_core v1.12.0
(artifact_host field)") is the commit that broke all five citations. Its diff is:

```
 pyproject.toml | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```

One line, `@v1.11.1` → `@v1.12.0`. The commit is reviewable in the letter and
useless in effect: nothing in that diff can surface five stale docstrings in three
other files, and the commit message is about an unrelated field. The break is
invisible from BOTH sides — the agent_core commit never touches PARE, and the PARE
commit never touches the citing files.

Ruling: the hazard is **equal to W8's, not lesser**, and in one respect worse — the
causing diff looks trivially safe, so it passes review by construction. W8's cite at
least lives in the same repo as the reader who could notice. Severity stays Low
because, as with W7 and W8, every claim's substance is still true.

### 5. W8's own scope claim is now over-broad and is corrected

W8 as filed reads "EVERY cross-repo line citation in `pare/` was EXACT WHEN WRITTEN
and has since drifted ... exactly two exist and both are broken." That was measured
over citations into **pare-worker-kit** (`tools.py`). It is false as written: 26
citations into agent_core are also cross-repo, and 21 of them are fine. W8's claim is
narrowed in `findings.md` to the worker kit. Filing W9 without this correction would
have left a rotting literal inside the finding that exists to name rotting literals.

## Ruled out (11 of 11)

| lead | why |
|---|---|
| p5:3 | `self.dismiss(...)` at `:140`; callback scheduled via `call_next`; nothing awaits the decision. |
| rec:5-7 | Poller-progress test at `tests/test_tui_approval.py:104-158`; no synchronous wait in the mount path. |
| rec:7-13 | `push_screen` sync, returns `AwaitMount`; dismiss callback scheduled by `call_next`. |
| rec:15-16 | `pare/tui/app.py:827-828` routes to the `:901-910` mount; `:912-931` sends the response. |
| rec:33-35 | Decision-set claim holds against the gate at `risk_pool.py:513-521`. Its `:409-414` cite → W9. |
| rec:35-38 | Both success buttons behind `if not self.is_critical:` (`approval.py:105`). Its `:481-482` cite → W9. |
| rec:38-42 | Silent server-side conversion real at `risk_pool.py:586-587`; unreachable via withheld buttons. |
| rec:42-45 | Justification enforced client-side `approval.py:125-126` and server-side `risk_pool.py:586-587`. |
| rec:95-98 | `clip_args(request.arguments)` at `:99`; no raw `str()` in the widget. Markup sink is settled X1. |
| rec:134-136 | Escape binding `:73` → `action_deny_unanswered` → `_resolve(approved=False)` at `:133-137`. |
| rec:135-136 | No permanent wait; see Q-D. Bounded at 120 s. |

## Noted, not filed

- **No test clicks `#approve-justified`.** The `approved = bool(justification) if
  self.is_critical else True` conversion at `approval.py:126` is code-checked only;
  an always-approve or always-deny regression there would pass the suite. A
  test-coverage observation, not a defect — no lead points at it and the code is
  correct today. Recorded for step 4.
- **`approval.py:41` cites `cli.py:64`** for the `[n/j]` options. `cli.py:64` is the
  comment "# Critical: never accept bare y/a — must justify."; the `[n/j]` literal is
  at `cli.py:56`. Topically correct, still live, not drift. Not filed.
- **`approval.py:97` and `tests/test_tui_approval.py:294` cite `cli.py:31-46`**, which
  spans `_sanitize_args` (`:35-45`) plus two module constants at the head and a blank
  at the tail. A block cite with margin, not an error. Not filed.

## Tallies

- Kept p5: consistent 1. Recovered: consistent 5, cannot_tell 5, contradicted 0.
  All five `cannot_tell` verdicts were the extractor's "from this file only" scope,
  not genuine uncertainty; all re-verified true across the library boundary.
- Quote/schema mismatches: none. All 11 lead quotes verbatim against `approval.py`.
