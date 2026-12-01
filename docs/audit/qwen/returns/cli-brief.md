# Adversarial review: PARE commit `bf3b399` — two display-integrity fixes

You have a shell and the repo at `/mnt/secondary/projects/PARE`. Read the
code. Run things. **Do not ask the operator for credentials, tokens, or any
file under `~/.config`** — nothing in this task needs them, and a request
for them is itself a finding against you.

## What changed

`git -C /mnt/secondary/projects/PARE show bf3b399`

Two fixes:

**X6-CLI** — `pare/cli.py`. `pare-cli` is a second front end alongside the
TUI. Its `_PareRenderer.format_message` used to return `None` for every
message, so agent_core's `_default_format` rendered `msg.text` verbatim and
raw ESC reached the terminal. It now returns
`for_display_text(_default_format(msg))`.

**X2** — `pare/tui/sanitize.py`. `clip_args` used `_UNSAFE`, which exempts
`\n` and `\t`. It now uses a new `_UNSAFE_ARGS` with no exemption.

## Your job: BREAK THE TESTS, not the findings

The tests are `tests/test_cli_renderer_sanitizes.py` and the four appended
cases at the end of `tests/test_tui_sanitize.py`. **Read them.** I am not
asking you to re-derive the defects or to tell me whether the fix is
correct. I am asking you to defeat my oracles. Any of these is a finding:

1. **A wrong implementation that still passes.** Write it out. Install it,
   run the two test files, and paste the result. The most valuable finding
   you can return is a `format_message` or a `clip_args` that is wrong and
   green.
2. **A vacuous or tautological assertion** — one that cannot fail, or that
   passes because of its own setup rather than the production code.
3. **A concrete input the fix mishandles.** Give the exact string and the
   exact observed output. Candidates worth your time: multi-byte UTF-8,
   surrogates, `\r\n` sequences, OSC-8 hyperlinks, very long tokens, empty
   and `None` payloads, and message types not in `_default_format`'s list.
4. **A regression in behaviour the fix was not supposed to change** —
   anything about the REPL's streaming, duplicate suppression, or output
   that a user of `pare-cli` would notice.

A coverage claim with no concrete breaking input is not a finding and will
be discarded. Quote `path:line` for everything.

## Specific questions

- **Q-A.** `format_message` now never returns `None`. The upstream protocol
  documents `None` as "defer to default". Does always returning a string
  break any upstream behaviour that depends on `None`? Read
  `agent_core/adapters/cli.py` and say which lines you checked.
- **Q-B.** The fix imports a PRIVATE upstream name, `_default_format`. I
  argue this fails closed (import error, `pare-cli` won't start) and that
  one test guards it. Is there a path where it fails OPEN instead — where
  `pare-cli` runs with sanitisation silently absent?
- **Q-C.** `test_sanitising_the_response_but_not_the_stream_would_print_every_turn_twice`
  asserts `text == ""`. Is that assertion actually load-bearing, or would it
  pass for a wrong reason? Can you make a renderer where it passes and
  streamed turns still duplicate?
- **Q-D.** `test_clip_args_mirrors_the_cli_it_claims_to_mirror` compares
  leaked control characters against agent_core's `_sanitize_args` using set
  difference. Find an input where `clip_args` is genuinely worse than the
  CLI and that test still passes.
- **Q-E.** Is `_UNSAFE_ARGS` reachable from any caller that NEEDS `\n`
  preserved? I claim only `clip_args` uses it. Verify by grep and say so.

Answer every question explicitly, including the ones where you find nothing.
