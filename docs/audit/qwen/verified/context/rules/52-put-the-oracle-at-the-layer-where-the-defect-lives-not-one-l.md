# REUSABLE — put the oracle at the layer where the defect lives, not one layer upstream of it


Four instruments in this audit could not see what they appeared to measure, and
all four failed the same way: they asserted on a value one layer UPSTREAM of
the layer where the behaviour goes wrong. Collected here because the fix phase
hit three of them in one session and the pattern is now cheap to recognise.

| instrument | asserts on | where the defect lives | so it cannot see |
|---|---|---|---|
| `tests/test_publish_artifact_descriptor.py:68` | an f-string built from the same dict as the code | the SHELL that parses the line | quoting, at all (rule 42) |
| `tests/test_tui_approval.py:291-310` | `Static.content`, the source string | the RENDERER, which interprets markup | markup interpretation (X1/X4) |
| `test_status_bar_reflects_source_failure` | `render_for`, the pure-text seam | `Static.update`'s markup parse | `[fake cursor=0]` being eaten |
| `shlex.split`, considered as X7's oracle | a word-splitter that is not a shell | `/bin/sh`'s metacharacter handling | any payload without whitespace |

The pull is real in each case: `.content` is a public attribute, `render_for`
is documented as the test seam precisely because it needs no mounted App, and
`shlex` is in the standard library and feels authoritative about shell words.
The upstream layer is always the convenient one.

**The test.** Name the component that actually produces the wrong output —
the shell, the renderer, the markup parser — and ask whether your assertion
runs that component. If it does not, the assertion is about the input to the
thing that misbehaves, which is exactly where the bug is invisible.

**What it cost and what it bought.** The `render_for` case is the sharpest: the
seam is CORRECT and unaffected by the defect, so the test is green, honest, and
blind, and a live operator-visible defect (pane health and the `fake` marker
absent from the status bar) survived every run of it. Moving the oracle down
one layer — `render_line(y).text` off the mounted widget, `Strip.text` off the
live `RichLog`, a real `/bin/sh` with a recording `scp` on `PATH` — found all
four, and in the X7 case the recording `scp` also proved the fix, since a
quoted path yields exactly one invocation with one literal argument.

**Keep a KEEP case at the same layer.** An oracle moved down a layer is
easy to satisfy by emptying the sink. Each round of the fix phase therefore
carries one test asserting what must SURVIVE at that same rendered layer —
Markdown styling still renders, plain command output keeps its column
alignment, the echo keeps its `bold cyan` span, a benign approval still names
its tool and tiers. Those passed before the fix as well as after, which is the
point: they are the half of the invariant that stops the other half from being
satisfiable by deletion.
