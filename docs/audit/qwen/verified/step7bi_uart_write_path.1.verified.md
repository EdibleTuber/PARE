# Verified: step 7b-i — the UART write path

- Repo: PARE, `main`, HEAD `c2ee4ed`. Reviewer: `reviewer-egpu` /
  `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 133-line RETURN, exit 0, **390 seconds**.
- **First dispatch under the per-finding context protocol.** `INDEX.md` measured 99 —
  correct. It opened exactly the five files the brief named (`X1`, `X3`, `X6`, `Q9`,
  `X7`) and nothing else. It also ran under `dispatch.sh`'s watchdog, after two
  unprotected attempts at this same brief hung for ~1h and 1h14m.
- Reviewer outcome: **zero findings, a clean result argued from source.**
- Synthesis outcome: **the clean result is CONFIRMED**, plus **W11** and **W12**, both
  found while re-adjudicating it.

## The clean result, confirmed

The operator's path is six hops with no approval, no tier check and no sanitisation,
from `uart.py:192-202` `on_input_submitted` through `submit` → `Pane.send` →
`McpConsoleSource.send` → `_call` → `MCPClient.call_tool`. That is the documented
design, stated in the code at `uart.py:368-374`: the risk gate "exists to contain a
WORKER the model dispatched to and cannot trust to self-report its wire tier; an
operator typing at a console they are already looking at is not that caller."

The MODEL's route is a different path and it IS gated:
`RiskAwareToolPool.call_tool` → `_resolve_declared` → `risk_pool.py:513`
`if effective in ("high", "critical")` → `_await_operator`.

Synthesis verified the two load-bearing claims the reviewer made:

1. **The tier source.** `workers.yaml:133` is `risk_default: high`, and the comment at
   `:127-132` records that it was raised from medium precisely because a medium floor
   meant a hardware tool that failed to advertise a tier "DISPATCHED WITH NO PROMPT AT
   ALL".
2. **The floor cannot be undercut.** `_resolve_declared` applies it as a RATCHET:
   `if _TIER_ORDER[floor_high] > _TIER_ORDER[declared]: declared = floor_high`, with
   the comment "it is derived from the operator's own workers.yaml, not from anything
   the worker advertised". So a worker advertising `low` for `console_send` is still
   gated at `high`.

`hardware_console_send` is NOT pinned in `risk_overrides` — verified — so it does rely
on the floor, exactly as the reviewer said.

## What the reviewer missed, one line down

It concluded "the model cannot bypass this gate" from `risk_pool.py:513`. The next
line, `:514`, is:

```python
if effective != "critical" and self.is_session_approved(worker, tool):
```

A **high** tool can be session-approved; a critical one cannot. So one approval covers
every later call. Synthesis nearly filed this X-class — and it is **NOT a finding**.

`specs/2026-09-12-pare-hardware-mcp-design.md:124-145` (B6) decides the tier
deliberately: "The tier encodes **persistence**, not direction", and `critical` "would
mean a typed justification per keystroke, and the realistic outcome of that is the
operator abandoning the tool for `picocom`." It then states the accepted risk under the
heading "The accepted risk is larger than an earlier draft stated" — and states it more
fully than synthesis had derived: the approval key is `(worker, tool, generation)` and
nothing else, so every later `console_send` runs unprompted **with any payload**, and
the model may `console_close` (low) / `console_open` (medium) a *different* by-id device
and send to that target under the first approval.

A documented, quantified, accepted risk is not a finding. The residue was a
documentation defect next to it — W12.

## W11 [W][Low] — live config cites the gate at a line that is not the gate

`workers.yaml:128` cites `risk_pool.py:386`; `:386` is `tier_source=None,`, the tail of
a telemetry record. The gate is `:513`. `workers.yaml:205` cites `:387` (a blank line)
beside `:454` and `:463`, which are both accurate — a partly-stale citation, the hardest
kind to notice.

**Fifth broken-ruler instance.** W9 reported "26 agent_core citations, only 5 stale" and
listed sites in `pare/` and `tests/`; `workers.yaml` is YAML, so a Python-scoped census
could not contain it.

A full-repo census for this finding found ~60 `risk_pool.py:NNN` citations, mostly in
`docs/superpowers/`. **Those are deliberately out of scope**: a dated plan citing the
code as it stood is a historical record, not a live pointer. Only runtime-read config
and code are in the W8/W9/W11 class. Recorded so a later dispatch does not file fifty
rows off one grep.

## W12 [W][Low] — the spec asserts a pin that does not exist

B6 says `console_send` is "tier `high`, **pinned as `hardware_console_send`**".
`grep -n 'console_send' workers.yaml` returns nothing. Behaviourally inert today, since
the floor ratchets to the same tier — which must be stated so nobody reads this as an
open gate. What is lost is the pin's second purpose, stated at `workers.yaml:197-201`:
the pin list is what the coverage test reconciles tool NAMES against, so it "forces the
tool names to be reconciled against these patterns rather than shipped past them". An
unpinned tool is invisible to that reconciliation.

## Note on the dispatch itself

390 seconds, against two hours of hanging on the same brief. The context protocol and
the watchdog both did what they were built for on their first real run. The reviewer
also did what the brief asked and said so plainly — "a clean result stated precisely is
worth more than a speculative finding" — after step 6a's brief had primed a
manufactured finding by naming the shape it expected.
