# REUSABLE — the reviewer's context window is 131072 tokens; budget it


MEASURED, not inferred. The local servers report `n_ctx: 131072` on
`/slots`. Step 7b's prompt reached **79059 tokens** — 60% of the window spent
before the reviewer wrote a word — and it hung: the server showed
`is_processing: false` with `n_prompt_tokens_processed: 0`, the client held no
socket at all, GPU 1 sat at 0% with the model resident, and the dispatch
produced ZERO bytes in an hour before synthesis stopped it. Dispatch 46 hung
the same way for 6h32m. Two hangs, one cause shape.

The driver was the context protocol, not the brief. Every dispatch was told to
read `carry_context.md` IN FULL and confirm its `wc -l`, and that file grows
with every dispatch closed: 1048 -> 1213 -> 1285 -> 1343 -> 1355 lines, 84 KB
/ ~23k tokens. The audit's own accumulated output had become the largest input
to each dispatch, and it grows monotonically — so the protocol was guaranteed
to fail eventually, and did.

**The fix: context is written finding by finding.** `docs/audit/qwen/mkctx.py`
generates `verified/context/<ID>.md`, one self-contained file per finding (39
of them), plus `rules/` for the reusable method facts and `seeds.md` for the
environment facts. `INDEX.md` is one line per finding — 95 lines — and is the
only file read in full. A brief names the handful of findings its surface can
collide with; the reviewer opens those and nothing else.

Measured effect on a 7b-shaped prompt: **~25.2k tokens -> ~8.6k** (INDEX +
seeds + the 7 relevant findings + the brief). Both generators are derived from
`findings.md` and `established_context.md`, so there is no second hand-kept
copy to drift.

RULES, in order of how much they cost to learn:

1. **Never put `carry_context.md` in a dispatch prompt.** Its generated header
   now says so. It stays as synthesis's own flat reference.
2. **Name the findings a brief fences off; do not hand over the whole
   register.** "Do not re-file X1-X6" plus `context/X1.md`...`context/X6.md`
   is a few hundred tokens. "Read carry_context.md" is 23k.
3. **Zero bytes written is the hang signature.** `opencode run` streams, so a
   live dispatch grows its return file continuously. 0 bytes at 10+ minutes
   means dead, and the confirmations are: 0.0% CPU in `ep_poll`, no socket to
   the server, and the server's own `/slots` showing a queued prompt with
   `n_prompt_tokens_processed: 0`. Check `/slots` — it is the half of the
   evidence that lives outside the client.
4. **Scope a dispatch to one surface.** 7b asked for two unrelated surfaces
   (the UART write path AND the mitm risk tiers), seven files across four
   repos, and five questions. The context protocol made the prompt large; the
   brief's own breadth made it larger. Split by surface.

Note honestly what this does NOT establish: 79059 < 131072, so the prompt did
not overflow the window, and the hang's precise mechanism is unproven. Context
pressure is the aggravating factor that both hangs share, not a demonstrated
cause. The fix is right regardless — it buys back 16k tokens per dispatch and
removes an input that grows without bound — but do not record it as a solved
root cause.
