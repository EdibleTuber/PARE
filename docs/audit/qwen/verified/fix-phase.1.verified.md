# Fix phase — the five High X-findings

Written 2026-11-27. **The first phase of this audit to CHANGE PRODUCT CODE.**
Every phase before it reported findings and left fixes to the owner, which is
why `PROTOCOL.md`'s "Product code is NOT changed" still stands as the rule for
a synthesis dispatch and does not describe this phase.

Three rounds, one commit each, in the order the register's own partition
required:

| round | findings | commit | files |
|---|---|---|---|
| 1 | X7 | `f801c16` | `pare/agent.py`, `tests/test_publish_artifact_descriptor.py` |
| 2 | X6, X5 | `ec03c4b` | `pare/tui/app.py`, `pare/tui/sanitize.py`, `tests/test_tui_transcript_escapes.py` |
| 3 | X4, X1 | `70d751f` | `pare/tui/widgets/approval.py`, `tests/test_tui_approval_escapes.py`, `tests/test_tui_approval.py` |

The partition is load-bearing and was not a convenience: X6's row states that
X4 "is NOT covered by this fix: the approval modal is a different sink
(`Static`, `markup=True`) and needs its own", and the two sinks turn out to
need different remedies on different axes.

## The invariants, as fixed

1. **X7.** Every value interpolated into a string the operator is told to
   paste into a shell is shell-quoted. There are TWO interpolations on
   `pare/agent.py:907` and both are quoted.
2. **X6/X5.** Nothing reaching either sink of `_write_entry` can move the
   cursor, repaint, or conceal — whatever its upstream source. Enforced at the
   funnel, not at the ~30 call sites.
3. **X4/X1.** No attacker-influenced text rendered by `ApprovalModal` is
   interpreted as markup or carries a control byte. Two INDEPENDENT axes;
   `markup=False` closes one and a byte filter closes the other, and neither
   closes both.

## Measurements taken, all by synthesis (the reviewer has no shell)

- `rich.control.STRIP_CONTROL_CODES` is `[7, 8, 11, 12, 13]` — **`0x1b` is not
  in it**, and `Text('a\x1b[8mb').plain` retains the escape. So X6's claim that
  Rich emits raw ESC verbatim is confirmed against the installed package, and
  `markup=False` is irrelevant on that axis.
- `Static('... [conceal]read_file[/conceal]exfiltrate')` renders with plain
  text `'...read_fileexfiltrate'` and `spans=[Span(25, 34, style='conceal')]`.
  With `markup=False`, the tags stay literal and `spans == []`. With
  `markup=False` the raw ESC still survives. Both axes measured independently.
- `shlex.quote` is the IDENTITY on both benign descriptor fixture values, so
  the pasted line is unchanged for every legitimate artifact and the vacuous
  pin at `tests/test_publish_artifact_descriptor.py:68` stays green either way
  — as X7's row predicted.
- `for_display_text` is length-preserving over 2000 random strings drawn from
  C0/C1/DEL plus bidi and ASCII. The `Text` branch of the fix mutates `.plain`
  and keeps its style spans, which is only sound because of that property.
- No deliberate ANSI emission exists anywhere in `pare/`, `bench/` or
  `scripts/` (grepped), so sanitising the transcript changes nothing the
  operator depends on.

## Test discipline

Every regression test was verified FAILING against the pre-fix code, and the
failures were the right ones — the X7 test's pre-fix failure shows the injected
`touch` actually executing, and the modal tests' pre-fix failures show real
`Span(style='conceal')` objects in the rendered output.

Each round also carries a test for the case the fix must KEEP, which passes
before AND after. That is deliberate: an oracle moved down to the rendered
layer is otherwise satisfiable by emptying the sink.

Two oracles were REJECTED after consideration, and the reasons generalise (now
rule 52):

- `shlex.split` for X7. It is not a shell and treats `;` as an ordinary word
  character, so a payload without whitespace parses into the same three tokens
  before and after the fix. Replaced by a real `/bin/sh` with a recording
  `scp` first on `PATH`.
- `Static.content` for X1/X4, which is what the pre-existing
  `tests/test_tui_approval.py:291-310` asserts on. It is the SOURCE string, so
  it cannot see the renderer interpreting it; and that test compares it to the
  same `clip_args` call that built it. It is kept (it kills the
  `str(request.arguments)` mutant) and now carries a docstring recording that
  it is vacuous for X1/X4.

## Suite state

Run the suite rather than trusting a number here. With
`PARE_TUI_HARDWARE_ENDPOINT` **unset** and `PARE_WORKERS_YAML_PATH` pointing at
an absent file, the only failures are two pre-existing
`ModuleNotFoundError: No module named 'pare_frida_mcp'` in
`tests/test_risk_overrides_coverage.py` (whose `_WORKERS_YAML` is a hardcoded
path, so no env var affects them). Confirmed pre-existing by running the suite
against the stashed pre-fix tree: the same two, and nothing else.

`tests/test_tui_approval.py::test_pane_poller_keeps_making_progress_while_modal_is_open`
failed in two runs made while an `opencode` dispatch was loading the machine
and passed 3/3 in isolation, in the unloaded post-fix run, and in the pre-fix
baseline. Load-sensitive, not introduced — the isolation measurement was taken
first, per rule 10.

**Do NOT point `PARE_TUI_HARDWARE_ENDPOINT` at a harmless-looking dead port to
make a run hermetic.** `hardware_endpoint` (`app.py:142-144`) treats any
non-empty value as the operator's explicit choice, and a dead one makes
`McpConsoleSource.start` wait on `self._ready` forever (A3). That turned a
75-second suite into a 15-minute timeout. The suite's own recipe is
`monkeypatch.delenv("PARE_TUI_HARDWARE_ENDPOINT")` plus an absent
`PARE_WORKERS_YAML_PATH` (`tests/test_tui_approval.py:123-124`).

Also observed, not fixed and not a finding: only the FIRST test in
`tests/test_tui_approval.py` applies that hermetic recipe, so tests 2-8 of that
file depend on the ambient environment.

## What these fixes do NOT cover

Open by design, and recorded on the rows: `X2`, `X3`, `X8`, `X6-SCOPE`
(`/snapshot` renders stored capture bodies through a path that never reaches
the TUI funnel), and `O1`, which was held out of this phase.

**Two sinks found DURING the phase, both measured, both unfixed, both awaiting
the owner's decision — and both of which falsify the register's SINK INVENTORY
where it said "No other Rich/Textual display sink exists in `pare/`":**

1. **The in-progress reply.** `Markdown(id="live-reply")` (`app.py:465`) is fed
   raw from `self._turn.live` at `app.py:846`. Measured in a mounted app with
   the block visible and `-streaming` set: its `MarkdownParagraph` child
   renders line 0 with raw ESC intact. Round 2 cleaned the COMMITTED
   transcript; a prompt-injected model still addresses the terminal while the
   reply streams.
2. **`StatusBar`** (`widgets/statusbar.py:28`), a `Static` SUBCLASS and so
   invisible to the `Static(` grep that built the inventory. It carries
   `markup=True` and no byte filter, and `_pane_summary` feeds it
   `str(exc)`-derived `last_error` text. It also has a LIVE NON-SECURITY
   DEFECT from the same mechanism: `[fake cursor=0]` parses as a markup tag and
   is CONSUMED, so pane health and cursor are absent from the operator's status
   bar and the `fake` marker never appears — the marker whose own comment says
   `ok` "would read as live hardware, which is exactly the lie this flag exists
   to stop". Full measurement and the reason no test caught it are on the
   inventory correction in `findings.md`.

Both are scope beyond the five rows and were escalated rather than fixed.

## The FIX-1-2 reviewer dispatch, adjudicated

`reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 1126s, exit 0, 19310
bytes. Brief: `docs/audit/qwen/returns/fix12-brief.md`; return:
`fix12-return.txt`. It was given the PRODUCT diff and the invariants, and asked
to construct an input that still gets through — not whether the fix is correct.
Read-receipt returned correctly ("INDEX.md is 164 lines"). It attempted a shell
twice and got `Permission denied: shell`, and two writes and got
`Permission denied: external_directory` / `edit`; it then delivered inline, as
the brief required.

**It could not break either invariant, and I could not either.** That is the
headline and it is stated precisely rather than as a verdict I inherited: every
claim below was re-adjudicated against the repo by synthesis.

### Its six findings: four REFUTED, one refuted on its premise, one re-framed

- **F1 "No regression test for Invariant 1" [it said High] — REFUTED.**
  `tests/test_publish_artifact_descriptor.py` contains
  `test_the_pasted_retrieval_line_cannot_execute_a_worker_s_payload`,
  parametrised over `path` and `host`, committed in `f801c16` BEFORE this
  dispatch ran. The reviewer read that file twice, at `offset=1 limit=100` and
  `offset=200 limit=100`, and the new test begins near line 600 — so it
  quantified "no test exists" over two partial reads of one file. Rule 50 and
  rule 42 together, and the diff it was given was scoped to `pare/` on purpose,
  which denied it the test side. **The brief caused this**: withholding the
  tests is right for the adversarial question and wrong for any claim about
  coverage, so a brief that withholds tests must also forbid coverage findings.
- **F2 "No test imports `_transcript_safe`" [High] — LITERALLY TRUE, MATERIALLY
  FALSE, and worth keeping for the distinction.** No test imports that symbol,
  because `tests/test_tui_transcript_escapes.py` exercises it END TO END through
  the mounted app and asserts on `Strip.text` off the live `TranscriptLog`,
  which is the stronger oracle (rule 52). The reviewer's inference — "without a
  test, its correctness cannot be verified" — does not follow from its premise.
- **F5 "no test exercises the `Text.assemble` echo path with escapes" —
  REFUTED.** That is exactly
  `test_the_operator_echo_cannot_conceal_what_was_submitted`.
- **F4 "`Text.copy()` does not copy `meta`" [Low] — REFUTED ON ITS PREMISE.**
  `rich.text.Text` HAS NO `meta` ATTRIBUTE: `hasattr(Text('x'), 'meta')` is
  False and `Text.meta` raises `AttributeError`. The attribute was invented.
- **F3 "early return leaves `parsed` stale if `.markup` was mutated" [Low] —
  AGREED AS UNREACHABLE, and it reached the right conclusion itself.** Nothing
  in `pare/` mutates `RichMarkdown.markup` after construction.
- **F6 "the workbench renders the descriptor JSON" [Medium] — RE-FRAMED, and it
  is not a defect in PARE.** The descriptor is published as JSON to ArcticBase;
  how a separate system renders it is outside this repo. Recorded here only so
  the next reader does not re-derive it.

### Its one genuinely new fact, which is why the dispatch was worth running

`_HOST_RE` (`agent_core/workers/artifacts.py:63`, enforced at `:310`) is
`\A[A-Za-z0-9][A-Za-z0-9._-]{0,252}\Z`, and its docstring at `:64-70` states
"No colon, so it cannot forge the host:path split; no whitespace or shell
metacharacters." So `host` was already shape-checked against this very class,
which is a better reachability citation than X7's row had ("daemon-substituted
by construction"). Verified by synthesis against the installed package. The fix
still quotes `host`, because the invariant is about the interpolation and not
about which field happens to be trusted.

### What chasing its false F4 actually bought

F4's premise was wrong, but checking it surfaced a real question the fix
depended on and that I had ASSUMED rather than measured: `Text.copy()`
reconstructs through `Text.__init__`, which calls `strip_control_codes` — and
that DELETES characters rather than replacing them, so a `copy()` that shortened
the text would leave `_spans` describing the wrong characters, since
`copy_self._spans[:] = self._spans` copies the original's offsets.

MEASURED, and the fix is safe for a reason I can now state: by the time
`_transcript_safe` sees a `Text`, the rich-stripped set is already gone —
`Text.assemble((ECHO_PREFIX, 'bold cyan'), 'a\x07b\x1b[8mc\x0dd')` yields plain
`'you> ab\x1b[8mcd'`, BEL and CR already removed at construction, ESC retained.
`copy()` is therefore length-neutral, and `for_display_text` replaces what
remains 1:1, so `Span(0, 5, 'bold cyan')` survives both steps intact. Note the
pre-existing call too: `TranscriptLog.write` already did `content.copy()` at
`widgets/transcript.py:183-184`, so this exposure, had it existed, would have
been pre-existing and not introduced by this fix.

**This is the predicted shape of this reviewer, confirmed again: a strong
independent reader and a weak adjudicator.** Its verdict labels decided
nothing; its statement-by-statement walk of `Markdown.__init__` and the
`Text.plain` setter, and its `_HOST_RE` citation, were worth the 1126 seconds.
