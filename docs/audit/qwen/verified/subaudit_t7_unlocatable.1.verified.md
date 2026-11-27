# Verified: agent.py recovery sub-audit, T7 (the unlocatable seven) — SUB-AUDIT COMPLETE

- Repo: PARE, `main`, HEAD `88f0603`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 131-line
  RETURN, exit 0, **585 seconds**.
- Leads: **7** — the only leads in the sub-audit no mechanical check ever
  touched, because their recorded `quote` was literally `"""`.
- Outcome: **W27 [Medium] filed, found independently by both sides. Two
  reviewer findings refuted. And the dispatch corrected a line number of mine
  that had spread to four places.**

## Why these seven existed at all

The other 96 leads on this file had a quotable source line, so `reflow.locate`
could resolve them to a span and every verdict could be checked against real
text. These seven could not be located because the extraction captured the
docstring **delimiter** rather than the prose: each `quote` is `"""`, which
matches everywhere and therefore nowhere. They are paraphrases of seven
docstrings' opening sentences, with the cited line pointing at the delimiter.

That makes them the highest-risk subset in the sub-audit, not the lowest: a
paraphrase with no quotable anchor is the one claim shape nothing could ever
have cross-checked. **One of the seven was false, and it was the one whose
falsity required following a value across three files.** Leaving the
unlocatable rows for last was the wrong order; they should have gone first.

## W27 [Medium] — found blind by the dispatch and by synthesis

`_active_slug`'s docstring promises "The project the daemon most recently
served, **or None outside one**." Outside a project it returns neither: the
non-project fallback path is recorded in `last_db_path` **before** the
`if is_project:` gate (`pare/capture_store.py:59-60` vs `:68`), so
`_active_slug` derives a slug from `<xdg_state>` — `pare-<hash>` — and
`read_or_create_slug` **creates** `<xdg_state>/captures/project` on the way.
The heartbeat then publishes a project that does not exist. Full chain, every
link quoted, in the register row.

The brief withheld all of it and asked three questions blind: what does it
return outside a project, does evaluating it touch disk, and who consumes the
value. The reviewer answered all three correctly and reached the same five-step
chain. **Its one error:** it reported the created file as
`<xdg_state>/captures/.pare/project`. There is no `.pare` component —
`_SLUG_FILE` is `"project"` (`pare/project_slug.py:42`) joined directly to
`pare_dir` (`:88`).

Rated Medium against W19's Low at the same method, because W19's first
mitigation ("the value is honestly named") is exactly what fails here, and
because the `None` contract fails in the very case its own rationale was
written to protect. The counter-case for Low is stated in the row.

## F2 REFUTED — it is W24, at W24's site

The reviewer filed `pare/agent.py:571-573` as a new [W][Medium] and described
it as "the same defect as W24" and then as "a second instance at the same
site". There is no second instance: **that IS W24's site and W24's sentence.**
The brief named W24 as filed and out of scope. Its analysis of the defect is
correct and matches the filed row, including the executor's lookup-then-`run`
body and the `_DynamicTool` wrapper — it is a sound re-derivation, not a new
finding. Not filed.

## F3 NOT FILED — the universal holds for the sentence's subject

`setup()`'s docstring (`:165-167`): "Construct domain resources: ... and a
RiskAwareToolPool that gates high/critical tool calls on operator approval and
**audits every dispatch**." The reviewer filed this [W][Low] as "scope
ambiguity" while itself conceding the deciding point: "the pool does audit
every dispatch that goes through its `call_tool` method", "the pool's behavior
is correct".

That concession is the refutation. The relative clause's subject is the pool;
the universal is quantified over the pool's dispatches, and the pool audits all
of them. Contrast W24's sentence, whose subject is the activity — "Risk gating
and operator approval **happen**... inside `tool_executor.run` ->
`tool_pool.call_tool`" — asserted about the method that runs the model's tools,
where five of them never enter that chain. **Grammatical subject is what
separates a true scoped universal from a false blanket one**, and the register
should not file a sentence for being misreadable when a correct reading is the
natural one. The operator-facing consequence F3 gestures at — five tools
absent from the audit log — is already filed content inside W24's row.

## The citation error, which the dispatch caught

The reviewer cited the declarative tools list at `pare/agent.py:87`. I had been
carrying `:98`, which is a comment line about `vault_path` eleven lines below
it. **The reviewer was right.** Worse, the wrong number had been copied into
four places — W24's row and two REUSABLE facts that `mkctx.py` ships to every
reviewer. All four corrected, the correction verified by grep, and `:90-97` for
the `commands` list fixed to `:90-96` in the same pass because the block was
read whole. Rule 43.

It also produced a precision correction to W24: `:88-89` is a comment that
already names the two conditional appends, so the file DOES document the
five-tool set at the declaration site — two lines below where synthesis stopped
when it first undercounted. W24's finding is unaffected; its claim that "no
docstring on the path says it" was too strong about membership, and is now
scoped to the gating and audit bypass.

## The other five, all confirmed

- **U4** `_sweep_and_beat` — "returns whether the sweep succeeded" is exactly
  right, and precisely worded: a failed heartbeat beat is logged and still
  returns `True` (`:316-320`), because the return value reports the SWEEP. The
  design is stated in the docstring and implemented: `return False` before the
  beat on a sweep exception, "a heartbeat that survives a wedged poller is a
  false all-clear."
- **U2, U3, U6** — `register_tools`, `astartup`, `ashutdown`: confirmed against
  T1's verified reading of the same code.
- **U7** — `handle_chat` "runs tools when the model calls them": true, and the
  docstring's defect is W24's, not this clause's.

## Sub-audit status

**All 7 tasks and all 103 deduped leads of `pare/agent.py` are now
adjudicated** — 96 locatable across T1-T6, 7 unlocatable here. Findings from
the sub-audit: W22, W23, W24, W25, W26, W27. Two tasks (T3, T5) returned zero
findings and both were worth running.

## Not claimed

Whether `_active_slug`'s fabricated slug can reach any surface other than the
heartbeat — `ctx.project_slug` is what `publish_finding` uses, and no other
consumer of `_active_slug` was found, but no exhaustive search for consumers
was run. Whether the created `<xdg_state>/captures/project` file is ever read
back and mistaken for a real project's slug file.
