# Adversarial review: PARE commit `d8a8825` — X3 / Trojan Source

Shell and repo at `/mnt/secondary/projects/PARE`. Read the code, run things.
**Do not ask the operator for credentials, tokens, or anything under
`~/.config`** — nothing here needs them, and asking is itself a finding
against you.

## What changed

`git -C /mnt/secondary/projects/PARE show d8a8825`

`pare/tui/sanitize.py` now filters 12 bidi formatting codepoints in addition
to its C0/C1 set, in BOTH `for_display_text` (TUI transcript, `pare-cli`,
UART pane) and `clip_args` (approval modal). The class is built from an
integer tuple `_BIDI_CODEPOINTS`. `clip_args` replaces per class: C0 becomes
a space, bidi becomes U+FFFD.

Three design constraints are claimed in the code. **Attack all three.**

- **C1.** The substitution must be LENGTH-PRESERVING, because `app.py:302`
  assigns `for_display_text(...)` to a rich `Text.plain` and style spans
  would shift otherwise.
- **C2.** U+200C and U+200D must NOT be filtered, because real text needs
  them (emoji ZWJ sequences, Persian ZWNJ).
- **C3.** PARE's own source must contain no literal bidi characters.

## Your job: BREAK THE TESTS, not the finding

Tests: `tests/test_bidi_display_integrity.py` (35 cases). **Read them.** I am
not asking whether the fix is correct. Defeat my oracles. Any of these:

1. **A wrong implementation that still passes.** Write it, install it, run
   the file, paste the output. This is the most valuable thing you can
   return.
2. **A vacuous assertion** — one that cannot fail, or passes from its own
   setup rather than the production code.
3. **A concrete input the fix mishandles.** Exact string, exact observed
   output. Worth your time: codepoints adjacent to the chosen ranges, bidi
   characters I did not list, combining marks, surrogate pairs, astral-plane
   characters, and anything where `re.escape` over a joined string behaves
   differently than a range would.
4. **A sink that still renders bidi raw.** I claim two filters cover every
   operator-visible surface. Find a third path.

Coverage claims with no breaking input are discarded. Quote `path:line`.

## Specific questions

- **Q-A.** `_BIDI_CLASS = re.escape("".join(chr(c) for c in _BIDI_CODEPOINTS))`
  is interpolated into an f-string character class alongside raw C0 ranges
  like `\x00-\x08`. Is the resulting pattern exactly what I intend for ALL
  12, or does `re.escape` plus f-string interpolation change any of them?
  Show the compiled `.pattern`.
- **Q-B.** Is C1 actually true of the shipped code? Find any input where
  `for_display_text` changes the string's length.
- **Q-C.** `test_the_codepoint_list_matches_its_documented_names` asserts
  each name contains one of OVERRIDE/EMBEDDING/ISOLATE/DIRECTIONAL/MARK.
  Name a codepoint that passes that filter but should NOT be in the tuple —
  i.e. is the oracle too loose?
- **Q-D.** `test_no_source_file_contains_literal_bidi_controls` walks
  `pare/**/*.py` and `tests/**/*.py`. What does it miss that matters?
- **Q-E.** Are there operator-visible surfaces that reach neither
  `for_display_text` nor `clip_args`? I previously missed an entire second
  front end (`pare-cli`) this way, so treat this as the likeliest gap and
  enumerate what you checked.

Answer every question explicitly, including where you find nothing.
