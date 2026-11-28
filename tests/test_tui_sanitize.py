"""Escapes from an untrusted board must not survive into rendered output."""
import pytest


@pytest.mark.parametrize("payload,unsafe_bytes", [
    (b"\x1b[2J", ["\x1b"]),            # clear screen
    (b"\x1b[1;1H", ["\x1b"]),          # cursor home
    (b"\x1b]0;pwned\x07", ["\x1b", "\x07"]),   # set window title (OSC)
    (b"\x07", ["\x07"]),               # bell
    (b"\x08" * 40, ["\x08"]),          # backspace run
    (b"\r" * 10, ["\r"]),              # carriage-return overwrite
])
def test_control_sequences_do_not_survive(payload, unsafe_bytes):
    from pare.tui.sanitize import for_display

    out = for_display(b"before" + payload + b"after")
    for unsafe_byte in unsafe_bytes:
        assert unsafe_byte not in out
    assert "before" in out and "after" in out


def test_newlines_and_tabs_are_preserved():
    """Over-sanitising makes a console log unreadable; these are legitimate."""
    from pare.tui.sanitize import for_display

    assert for_display(b"a\nb\tc") == "a\nb\tc"


def test_invalid_utf8_does_not_raise():
    from pare.tui.sanitize import for_display

    assert for_display(b"\xff\xfe ok")


def test_clip_args_bounds_a_huge_argument():
    from pare.tui.sanitize import clip_args

    out = clip_args({"script": "A" * 100_000})
    assert len(out) < 10_000


def test_clip_args_strips_control_chars():
    from pare.tui.sanitize import clip_args

    assert "\x1b" not in clip_args({"payload": "x\x1b[2Jy"})


# --- X2: clip_args inherited an exemption only for_display needs -----------

def test_a_newline_in_an_argument_value_cannot_forge_a_modal_line():
    """X2. `clip_args` renders tool arguments into the approval modal's args
    `Static`. It reused `_UNSAFE`, which exempts \\n and \\t deliberately --
    an exemption `for_display` NEEDS, because UART output has real
    newlines, and which `clip_args` never needed. So a model-chosen
    argument value could forge a line imitating the modal's own tier line.

    Low severity, and the reason is worth keeping: the REAL tier `Static`
    (`approval.py:91-94`) sits ABOVE the args widget, is not
    attacker-controlled, and cannot be concealed, so the forgery ADDS a
    contradicting line rather than replacing the true one. Fixed anyway --
    the operator should not have to adjudicate between two tier lines.

    Asserts the PROPERTY (the rendering is one line) rather than the
    substituted character.
    """
    from pare.tui.sanitize import clip_args

    out = clip_args({"path": "ok\ndeclared=low  effective=low"})
    assert "\n" not in out, f"argument value forged a second line: {out!r}"
    assert len(out.splitlines()) == 1


def test_a_tab_in_an_argument_value_cannot_shift_the_rendering():
    from pare.tui.sanitize import clip_args

    out = clip_args({"path": "a\tb"})
    assert "\t" not in out


def test_clip_args_mirrors_the_cli_it_claims_to_mirror():
    """`clip_args`'s own docstring says it mirrors agent_core's
    `_sanitize_args`. That claim was FALSE for \\n and \\t, which is what
    X2 is. Asserted as a RELATIONSHIP against the upstream function rather
    than as a literal expectation, so the two cannot drift apart silently:
    whatever upstream strips from a value, PARE must strip too.

    Scoped to control characters only. The two differ by design above
    \\x7f -- PARE's filter also covers the C1 range, which is X1's fix --
    so this asserts PARE is no WEAKER than upstream, not that they agree.
    """
    from agent_core.adapters.cli import _sanitize_args

    from pare.tui.sanitize import clip_args

    probe = "v" + "".join(chr(c) for c in range(0x20)) + "\x7f"
    mine = clip_args({"k": probe})
    theirs = _sanitize_args({"k": probe})

    leaked = {c for c in mine if ord(c) < 0x20 or ord(c) == 0x7f}
    theirs_leaked = {c for c in theirs if ord(c) < 0x20 or ord(c) == 0x7f}

    # THE ABSOLUTE ASSERTION COMES FIRST, and it has to.
    #
    # The `cli` reviewer dispatch found (F2) that the relative form below is
    # VACUOUS on its own: `leaked` is empty, so `leaked - theirs_leaked` is
    # empty, so `not ...` holds for free. MEASURED -- both sets print as
    # `set()`. It only becomes load-bearing if PARE regresses to leak MORE
    # than upstream, and it would pass if BOTH sides shared a bug. The X2
    # property is absolute, not relative, so assert it that way.
    assert not leaked, (
        f"clip_args leaked control characters into a one-line region: {leaked!r}"
    )
    # The relative form is kept as a DRIFT DETECTOR, which is all it ever
    # was: if upstream later strips something PARE does not, this says so.
    assert not leaked - theirs_leaked, (
        f"clip_args leaks control characters the CLI strips: {leaked!r}"
    )


def test_for_display_still_keeps_real_newlines_and_tabs():
    """The guard against over-fixing X2. `for_display` MUST keep \\n and
    \\t -- it renders UART output, where they are real content. If the X2
    fix had been applied to the shared `_UNSAFE` instead of to `clip_args`,
    this test is what fails, and the UART pane would have started flattening
    board output into one line."""
    from pare.tui.sanitize import for_display_text

    assert for_display_text("line1\nline2\tcol") == "line1\nline2\tcol"
