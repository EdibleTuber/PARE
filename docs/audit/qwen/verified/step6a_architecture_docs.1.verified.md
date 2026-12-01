# Verified: step 6a — docs vs code, the architecture claims

- Repo: PARE, `main`, HEAD `1e92f40` at dispatch. Reviewer: `reviewer-egpu` /
  `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 375-line RETURN, exit 0. `carry_context.md`
  measured 1213 — correct.
- Surface: `README.md` (95), `ARCHITECTURE.md` (258), `WORKERS.md` (120).
- Outcome: **1 finding (W10), 3 reviewer findings refuted** — one outright, one
  re-filed narrowly, one reclassified from finding to fix scope.

## W10 [W][Low] — the only finding

`README.md:41` heads "Two guards, because prose alone won't hold the model to it". The
heading is CORRECT: there are two guard modules, `pare/repeat_guard.py` and
`pare/handback.py`. The defect is the second bullet (`:46-49`), which says handback
fires "when it is stuck, or when it is about to commit to one of several near-duplicate
candidates" — two triggers, where the code has four, all routed through
`_settle_and_handback` (`pare/agent.py:674`):

| trigger | line | gate |
|---|---|---|
| unavailable worker | `:736` | `UNAVAILABLE_HANDBACK_AFTER = 2` (`:662`) |
| disambiguation | `:753` | `disambig_question` (`:751`) — the README's "near-duplicate candidates" |
| poll failure | `:789-790` | `POLL_FAILURE_LIMIT`, `poll_failure_question` |
| repeat-guard spin | `:814` | `spin_question` (`:812`) — the README's "stuck" |

The two absent ones are the two most likely to strand an operator who does not know to
expect a handback. Fix by stating the property rather than enumerating triggers — a
list of four rots on the fifth.

## Refuted

### F-B1 — outright

The reviewer filed `ARCHITECTURE.md:24` for paraphrasing a code comment: the doc quotes
*"a coarse final backstop"* while `pare/agent.py:600` reads "MAX_TOOL_ROUNDS stays only
as a coarse final backstop — with the", and it claimed the doc was "missing the word
'as'".

Verified programmatically: the doc's quoted fragment is a **verbatim substring** of the
comment. Nothing is missing; a quotation does not have to begin at a sentence boundary.

**My brief caused this.** It said "A quoted phrase that is a paraphrase is a finding in
this audit — W9 recorded exactly that pattern", and the reviewer produced one to match.
This is the third instance of the same brief defect, after dispatch 48 and dispatch 46;
the rule is now recorded in `established_context.md`.

### F-D1 — refuted as filed, re-filed as W10

Its claim: "the implicit claim 'these are the only two' is imprecise — there are at
least four distinct guard mechanisms." Wrong at that level. There are two guard
modules; counting four `_settle_and_handback` call sites inside one of them does not
make four guards, and the reviewer itself conceded the grouping was "valid
conceptual grouping" before filing against it anyway. The residue — two of four
triggers described — is real and is W10.

### F-A1 — reclassified from finding to fix scope

The reviewer filed three `512` literals and one `64 KiB` literal as "currently correct
but latent drift risk". All four ARE correct:

- `agent_core/capture/stub.py:14` `max_bytes: int = 512`, and its only caller
  (`agent_core/capture/layer.py:71`) does not override it → `README.md:60`,
  `ARCHITECTURE.md:151` correct.
- `agent_core/capture/store.py:56` `blob_threshold: int = 65536` → `ARCHITECTURE.md:170`
  correct. Synthesis specifically checked whether PARE might take the
  `blob_threshold=1 << 30` path at `store.py:106`; that is `open_memory()`, and
  `pare/capture_store.py:64` uses `CaptureStore.open(db_path)`, so the 64 KiB claim
  holds.

A correct value is not a defect, and filing it would make the register assert one. By
that logic every accurate cross-repo literal is a finding. The legitimate content is a
recommendation, recorded as **fix scope**: when W1–W10 and D3 are fixed by removing
rotting-prone literals, these four belong in the same edit.

This was the judgment question the brief's Q-A asked for, so the reviewer was right to
engage it; only the classification was wrong.

## Verified correct — the coverage, since the brief asked for it

- `ARCHITECTURE.md:153`'s budget formula vs `pare/agent.py:200` — exact.
- `MAX_TOOL_ROUNDS = 50` (`:608`), loop at `:695`, comment at `:600` — all three
  consistent with `ARCHITECTURE.md:20-24`.
- The reviewer reported the three mermaid diagrams, `README.md:90`'s Status
  assertions, and the `frida`/`static`/`mitm` registry claims in `WORKERS.md` as
  checked and correct.

**Evidence quality note for step 8:** synthesis independently re-verified the budget
formula, the round cap, both capture literals, the quote in F-B1, and the four handback
sites. The diagram and `WORKERS.md` checks are accepted on the reviewer's reading alone
and were NOT independently re-verified — they are the weakest-evidence part of this
dispatch and should be re-checked in step 8 if anything depends on them.
