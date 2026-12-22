"""Untrusted bytes → text safe to put on screen.

Target output is arbitrary bytes from a board under test
(pare-hardware-mcp contract.py:79-80), and tool arguments reaching the approval
modal are equally untrusted. Neither may carry terminal escapes into the
renderer.
"""
from __future__ import annotations

import re

# Everything in C0 except \n and \t, plus DEL and the C1 range. \r is included
# deliberately: a carriage-return run overwrites a line in place, which is a
# display-integrity problem even though \r is not an escape introducer.
_UNSAFE_C0 = r"\x00-\x08\x0b-\x1f\x7f-\x9f"

# X2: the same set WITHOUT the \n and \t exemption, for `clip_args`.
#
# The exemption above exists for `for_display`, which renders UART output
# where a newline and a tab are real content. `clip_args` reused `_UNSAFE`
# and so inherited an exemption it never needed: tool arguments are rendered
# into a ONE-LINE region of the approval modal, so a \n in a model-chosen
# argument value forged a second line imitating the modal's own tier line.
#
# This is the filter `clip_args`'s docstring always claimed it was -- a
# mirror of agent_core's `_sanitize_args` (`adapters/cli.py:31`), which
# strips all of C0 including \n and \t. It is deliberately a SEPARATE
# constant rather than a widening of `_UNSAFE`: widening the shared one
# would have made the UART pane flatten board output into a single line.
_UNSAFE_ARGS_C0 = r"\x00-\x1f\x7f-\x9f"

# X3 -- Trojan Source (CVE-2021-42574). These sit ABOVE the `\x9f` ceiling
# of the two filters above, so they survived both.
#
# WRITTEN AS INTEGERS ON PURPOSE. In a Python 3 raw string `\uXXXX` IS
# processed while `\xXX` is not -- the two are not symmetric -- so appending
# `\u202a-\u202e` to the raw patterns above embeds LITERAL INVISIBLE BIDI
# CHARACTERS into the source of the sanitiser that exists to remove them.
# Measured: it produced the unreviewable class
# `[\x00-\x08\x0b-\x1f\x7f-\x9f<12 invisible chars>]`. An integer tuple
# keeps the source auditable, and a test asserts the whole tree stays free
# of literal bidi controls.
#
# SCOPE IS BOUNDED AND THE BOUNDARY IS THE POINT. U+200C ZERO WIDTH
# NON-JOINER and U+200D ZERO WIDTH JOINER are deliberately ABSENT: measured,
# removing them splits a family emoji into two glyphs and changes the
# spelling of a Persian word. PARE renders strings extracted from APKs, so
# those are content. Homoglyph confusables (Cyrillic a for Latin a) are the
# same deception class and are NOT addressed here -- they cannot be closed
# by filtering at all.
_BIDI_CODEPOINTS = (
    0x202A, 0x202B, 0x202C, 0x202D, 0x202E,   # LRE RLE PDF LRO RLO (overrides)
    0x2066, 0x2067, 0x2068, 0x2069,           # LRI RLI FSI PDI     (isolates)
    0x200E, 0x200F, 0x061C,                   # LRM RLM ALM         (marks)
)

# The character-class fragment, built from the tuple so the two can never
# disagree. `re.escape` because a raw `-` or `]` in a future addition would
# otherwise change the class's meaning rather than being matched by it.
_BIDI_CLASS = re.escape("".join(chr(c) for c in _BIDI_CODEPOINTS))

# X3 composed onto each C0 filter. Two patterns because they differ by
# design: `_UNSAFE` exempts \n and \t for UART output, `_UNSAFE_ARGS` does
# not because the approval modal renders one line. Both get the same bidi
# class -- deception does not become acceptable in a one-line region.
_UNSAFE = re.compile(f"[{_UNSAFE_C0}{_BIDI_CLASS}]")
_UNSAFE_ARGS = re.compile(f"[{_UNSAFE_ARGS_C0}{_BIDI_CLASS}]")

_MAX_ARG = 200
_MAX_TOTAL = 1000


def for_display_text(text: str) -> str:
    """Strip anything that could move the cursor or repaint, from text that
    is already decoded.

    The byte filter, defined once. `for_display` is this plus a decode, for
    callers holding raw device bytes; the chat transcript holds `str` and
    needs the same filter without the decode. Rich does NOT do this for you:
    `rich.control.STRIP_CONTROL_CODES` is only BEL, BS, VT, FF and CR, so
    ESC survives `Text()`, `Text.from_markup()` and `Markdown()` alike --
    and `markup=False` closes the Rich-markup axis, not this one.

    LENGTH-PRESERVING: one replacement character per stripped character, so
    a caller holding offsets into the string (rich `Text` spans) stays
    aligned across the substitution.
    """
    return _UNSAFE.sub("�", text)


def for_display(data: bytes) -> str:
    """Decode with replacement (a board emits arbitrary bytes, not valid
    UTF-8) and strip anything that could move the cursor or repaint."""
    return for_display_text(data.decode("utf-8", errors="replace"))


def _arg_replacement(match: "re.Match[str]") -> str:
    """Replacement for `clip_args`, chosen PER CLASS.

    A C0 control becomes a space, which is what agent_core's
    `_sanitize_args` does and is honest -- a stripped tab reading as a space
    misleads nobody. A BIDI control becomes U+FFFD instead, because the
    approval modal is where the operator authorises the call and "something
    was removed here" has to be legible there. Measured: with a space, the
    RLO attack rendered as `path=/tmp/ gnp.exe`, which reads as a path
    containing a space rather than as a path that lied about its extension.
    """
    return " " if ord(match.group()) < 0xA0 else "\ufffd"


def clip_args(arguments: dict) -> str:
    """Render tool arguments for the approval modal: sanitised, per-argument
    clipped, then total-clipped. Mirrors the CLI's _sanitize_args
    (agent_core/adapters/cli.py:31-46)."""
    rendered = []
    for key, value in (arguments or {}).items():
        s = _UNSAFE_ARGS.sub(_arg_replacement, str(value))
        if len(s) > _MAX_ARG:
            s = s[:_MAX_ARG] + f"...(+{len(s) - _MAX_ARG} chars)"
        rendered.append(f"{key}={s}")
    out = ", ".join(rendered)
    if len(out) > _MAX_TOTAL:
        out = out[:_MAX_TOTAL] + "...(truncated)"
    return out
