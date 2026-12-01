"""X3 — Trojan Source (CVE-2021-42574) in PARE's operator surfaces.

U+202A-202E and U+2066-2069 sit ABOVE the `\\x9f` ceiling of `_UNSAFE`, so
they survived both `for_display_text` (TUI transcript, CLI, UART pane) and
`clip_args` (approval modal, transcript tool lines). The bytes reaching the
tool were always correct; only the operator was deceived.

SCOPE IS DELIBERATE AND BOUNDED. The joiners U+200C ZWNJ and U+200D ZWJ are
NOT filtered, and must never be: measured, removing them splits a family
emoji into two glyphs and changes the spelling of a Persian word. PARE
renders strings extracted from APKs, so that is content, not decoration.

Every "this survives" test below carries, in the SAME input, something that
must NOT survive -- rule 63. A preserve-only test passes against an empty
implementation, which is how the first version of the X6-CLI newline test
let an unsanitised renderer through.
"""
from __future__ import annotations

import re
import unicodedata as ud
from pathlib import Path

import pytest

from pare.tui.sanitize import _BIDI_CODEPOINTS, clip_args, for_display_text

# The attack class, written as integers so this file contains no invisible
# characters either (see test_no_source_file_contains_literal_bidi_controls).
OVERRIDES = (0x202A, 0x202B, 0x202C, 0x202D, 0x202E)
ISOLATES = (0x2066, 0x2067, 0x2068, 0x2069)
MARKS = (0x200E, 0x200F, 0x061C)
JOINERS = (0x200C, 0x200D)      # must SURVIVE
ESC = "\x1b[2J"                  # the thing that must never survive


@pytest.mark.parametrize("cp", OVERRIDES + ISOLATES + MARKS)
def test_for_display_text_neutralises_each_bidi_control(cp):
    """Per-codepoint, not one blended string: a filter that caught only the
    first member of a range would otherwise pass."""
    out = for_display_text(f"a{chr(cp)}b")
    assert chr(cp) not in out, f"U+{cp:04X} {ud.name(chr(cp))} survived"


@pytest.mark.parametrize("cp", OVERRIDES + ISOLATES + MARKS)
def test_clip_args_neutralises_each_bidi_control(cp):
    """The approval modal is the surface where deception actually costs
    something -- it is where the operator authorises the call."""
    out = clip_args({"path": f"a{chr(cp)}b"})
    assert chr(cp) not in out, f"U+{cp:04X} {ud.name(chr(cp))} survived"


def test_the_exe_that_reads_as_a_png():
    """X3 realised. U+202E reverses the run that FOLLOWS it, so
    `/tmp/` + RLO + `gnp.exe` displays as `/tmp/exe.png` -- an executable
    that reads as an image. Asserts the PROPERTY (the control is gone and
    the visible order is the real order), not the replacement character."""
    attack = "/tmp/" + chr(0x202E) + "gnp.exe"
    out = for_display_text(attack)

    assert chr(0x202E) not in out
    # The true suffix is still last, which is the whole point: the operator
    # must see what the tool will actually open.
    assert out.endswith("gnp.exe")


def test_the_substitution_is_length_preserving():
    """LOAD-BEARING FOR X6, not a style preference.

    `app.py:302` does `copied.plain = for_display_text(copied.plain)` on a
    rich `Text`, which keeps style spans aligned ONLY because the filter
    substitutes 1:1. A bidi fix that DELETED the controls, or replaced them
    with a visible `<RLO>` marker, would shift every span in the live
    `Text.assemble` caller at `app.py:807`. Measured both: deletion gives
    13 -> 12 and the marker 13 -> 17.
    """
    for cp in OVERRIDES + ISOLATES + MARKS:
        probe = f"abc{chr(cp)}def"
        assert len(for_display_text(probe)) == len(probe), f"U+{cp:04X}"


@pytest.mark.parametrize("cp", JOINERS)
def test_the_joiners_survive_because_they_are_content(cp):
    """U+200C/U+200D are NOT in scope and must not be. Carries an ESC in the
    same input (rule 63) so this cannot pass against an absent filter."""
    out = for_display_text(f"a{chr(cp)}b{ESC}")

    assert chr(cp) in out, f"U+{cp:04X} {ud.name(chr(cp))} was stripped"
    assert "\x1b" not in out, "the ESC in the same input survived"


@pytest.mark.parametrize(
    "label,text",
    [
        ("family emoji needs ZWJ", "\U0001F469‍\U0001F467"),
        ("Persian needs ZWNJ", "می‌خواهم"),
        ("mixed Arabic and Latin", "مرحبا world"),
    ],
)
def test_legitimate_international_text_is_untouched(label, text):
    """The cost side of the scope decision, asserted rather than assumed.
    PARE renders strings pulled out of APKs. Each input also carries an ESC
    (rule 63), so an absent filter fails here too."""
    out = for_display_text(text + ESC)

    assert out.startswith(text), f"{label}: text was altered -> {out!r}"
    assert "\x1b" not in out


def test_the_codepoint_list_matches_its_documented_names():
    """STOP THE CLOCK. The production tuple carries comments naming each
    control (LRE, RLE, PDF...). Rather than restate that list here as a
    literal -- which would rot the moment either copy changed -- this
    derives the names from `unicodedata` and asserts the set is exactly the
    bidi formatting characters, with the joiners excluded.
    """
    names = {cp: ud.name(chr(cp)) for cp in _BIDI_CODEPOINTS}

    for cp, name in names.items():
        assert any(k in name for k in ("OVERRIDE", "EMBEDDING", "ISOLATE",
                                       "DIRECTIONAL", "MARK")), \
            f"U+{cp:04X} {name} does not look like a bidi control"

    assert 0x200C not in _BIDI_CODEPOINTS, "ZWNJ must stay: Persian needs it"
    assert 0x200D not in _BIDI_CODEPOINTS, "ZWJ must stay: emoji need it"
    assert set(_BIDI_CODEPOINTS) == set(OVERRIDES + ISOLATES + MARKS)


def test_no_source_file_contains_literal_bidi_controls():
    """PARE's OWN TREE must not carry the attack it filters.

    In a Python 3 raw string `\\uXXXX` IS processed while `\\xXX` is not, so
    the obvious way to write this fix -- appending `\\u202a-\\u202e` to the
    existing `r"[\\x00-...]"` -- embeds literal invisible bidi characters
    into the source of the sanitiser meant to remove them. Measured: it did
    exactly that, producing an unreviewable character class. That is why the
    production filter is built from an integer tuple instead.

    This test guards the whole tree, not just that one line, because the
    hazard is general: a bidi control in any source file can reorder how a
    reviewer reads the code around it.
    """
    bad = {cp: chr(cp) for cp in OVERRIDES + ISOLATES + MARKS}
    offenders = []
    # EVERY .py file in the repo, not a named subset. The `x3` reviewer
    # dispatch found (F2) that the first version scanned only `pare/` and
    # `tests/` while this docstring claimed "the whole tree" -- it missed
    # bench/ (2 files), scripts/ (4) and docs/ (12). Derived by walking the
    # root and skipping only the virtualenv and VCS directories, so a new
    # top-level package is covered the day it is added rather than the day
    # someone remembers to extend a list here.
    skip = {".venv", ".git", "__pycache__", "node_modules"}
    paths = sorted(
        q for q in Path(".").rglob("*.py")
        if not any(part in skip for part in q.parts)
    )
    assert len(paths) > 50, f"the scan found only {len(paths)} files; it is not walking the tree"
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        for cp, ch in bad.items():
            if ch in text:
                offenders.append(f"{path}: U+{cp:04X} {ud.name(ch)}")
    assert not offenders, (
        "literal bidi control characters in source -- write them as \\uXXXX "
        "escapes in a NON-raw string, or as integer codepoints:\n  "
        + "\n  ".join(offenders)
    )


def test_the_c0_filter_is_unchanged_by_the_bidi_fix():
    """Regression guard on the X1/X6 axis. Widening the filter for X3 must
    not disturb what it already caught, and must not start stripping the
    newline and tab that `for_display` needs for UART output."""
    assert for_display_text("line1\nline2\tcol") == "line1\nline2\tcol"
    assert not re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]",
                         for_display_text("a\x1bb\x07c\rd\x9be"))


def test_the_modal_shows_bidi_tampering_as_tampering_not_as_a_space():
    """The approval modal is where the operator AUTHORISES the call, so it is
    the one surface where "something was removed here" has to be legible.

    `clip_args` substitutes a space for control characters, which mirrors
    agent_core's `_sanitize_args` and is right for C0 -- a stripped tab
    reading as a space is honest. It is WRONG for a bidi control: measured,
    the first version of this fix rendered the RLO attack as
    `path=/tmp/ gnp.exe`, which reads as a path containing a space rather
    than as a path that tried to lie about its extension.

    So the replacement differs BY CLASS, and this test pins both halves:
    C0 still becomes a space, bidi becomes a visible replacement character.
    """
    out = clip_args({"path": "/tmp/" + chr(0x202E) + "gnp.exe"})
    assert "�" in out, f"bidi tampering rendered invisibly: {out!r}"
    assert out.endswith("gnp.exe")

    # The C0 half is unchanged -- a stripped tab still reads as a space,
    # which is what upstream does and what the existing tests assert.
    assert clip_args({"k": "a\tb"}) == "k=a b"


# --- the X3 fix through `_transcript_safe`'s three arms -------------------
#
# Raised by the `x3` reviewer dispatch as F3. Its own claim was too broad --
# `tests/test_tui_transcript_escapes.py` DOES drive the real widgets, so the
# Markdown and Text arms are exercised end to end. But those tests predate
# X3 and assert only that ESC is stripped. Nothing asserted that a BIDI
# control is filtered through the Markdown rebuild or the Text arm, and the
# Text arm is precisely where the length-preservation invariant that forced
# the U+FFFD choice has to hold. That gap was real.


def test_bidi_is_filtered_through_the_markdown_rebuild_arm():
    """`_transcript_safe` must REBUILD a `RichMarkdown`, because
    `Markdown.__init__` renders from `self.parsed` and assigning `.markup`
    alone leaves the original tokens on screen. That was an X6 finding.

    THE ORACLE IS THE RENDER, NOT `.markup`, and that distinction is the
    whole point. The first version of this test asserted
    `chr(0x202E) not in out.markup` and a mutant that did exactly the wrong
    thing -- `content.markup = for_display_text(content.markup)` -- PASSED
    it, because that mutant cleans the very attribute the assertion reads
    while leaving `self.parsed`, and therefore the screen, untouched. An
    oracle that reads the attribute a wrong fix updates is no oracle.
    Measured: with this render-based version the same mutant fails.
    """
    import io

    from rich.console import Console
    from rich.markdown import Markdown as RichMarkdown

    from pare.tui.app import _transcript_safe

    attack = "/tmp/" + chr(0x202E) + "gnp.exe"
    out = _transcript_safe(RichMarkdown(attack))
    assert isinstance(out, RichMarkdown)

    buf = io.StringIO()
    Console(file=buf, width=80, no_color=True).print(out)
    rendered = buf.getvalue()

    assert rendered.strip(), "the markdown rendered nothing; the oracle is vacuous"
    assert chr(0x202E) not in rendered, "the bidi control reached the screen"
    assert "gnp.exe" in rendered


def test_bidi_is_filtered_through_the_text_arm_without_shifting_spans():
    """THE INVARIANT THAT FORCED U+FFFD, asserted at last.

    `app.py` mutates a rich `Text` through `.plain`, which keeps the style
    spans. That is safe ONLY because the filter substitutes 1:1. This builds
    a styled `Text` with a bidi control inside a styled run and checks that
    the control is gone AND every span still covers the same text it did
    before -- which is the property a deleting filter would break, and which
    no existing test checked.
    """
    from rich.text import Text

    from pare.tui.app import _transcript_safe

    t = Text()
    t.append("safe ", style="dim")
    t.append("/tmp/" + chr(0x202E) + "gnp.exe", style="bold red")
    before = [(s.start, s.end, str(s.style)) for s in t.spans]
    covered_before = [t.plain[s.start:s.end] for s in t.spans]

    out = _transcript_safe(t)

    assert chr(0x202E) not in out.plain
    assert [(s.start, s.end, str(s.style)) for s in out.spans] == before, \
        "span offsets moved: the filter is not length-preserving"
    # And each span still covers the SAME NUMBER of characters, with the
    # styled run still ending at the real extension.
    assert [len(x) for x in covered_before] == \
           [len(out.plain[s.start:s.end]) for s in out.spans]
    assert out.plain.endswith("gnp.exe")


def test_bidi_is_filtered_through_the_plain_string_arm():
    """The third declared type, which carries all `/`-command output."""
    from pare.tui.app import _transcript_safe

    out = _transcript_safe("/tmp/" + chr(0x202E) + "gnp.exe")
    assert chr(0x202E) not in out
