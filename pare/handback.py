"""Pure helpers for operator-handback checkpoints (see the 2026-07-18 spec).

No agent_core / worker changes: candidate classes are parsed from a grep result
(or its capture body), scanning L...; type tokens across the whole row so a
variant is found whether it is the enclosing class or a referenced type."""
from __future__ import annotations

import json
import os
import re

_LTOKEN = re.compile(r"L[\w/$]+;")

# Worker-prefixed tool names (agent_core prefixes by worker). Any new class-scoped
# dig-in / instrumentation tool that could commit to the wrong class goes here.
COMMIT_TOOLS = frozenset({"apk_list_methods", "apk_decompile_method", "frida_java_hook"})
NAME_SEARCH_TOOLS = frozenset({"apk_grep_smali"})
POLL_TOOLS = frozenset({"frida_read_hook_events", "frida_list_sessions"})

POLL_FAILURE_LIMIT = 3
"""Consecutive FAILED polls before handing back.

Polling is meant to repeat, which is exactly why POLL_TOOLS is exempted from
the spin guard in the chat loop -- an empty-but-successful poll is normal and
may repeat all turn. A poll that keeps ERRORING is a different animal: the
link is degraded or the worker is gone, and every further round buys nothing
while burning inference.

Three rather than one, because a single failed poll is routine on a network
(a reconnect, a momentary drop). Three consecutive failures with nothing
succeeding in between is a pattern, not a blip.
"""

# The two shapes agent_core's synthesized worker tools produce on failure --
# see make_tool_class._run in agent_core/workers/tool_factory.py, which
# returns f"{prefixed} call failed: {exc}" for a transport/protocol error and
# f"{prefixed} returned an error: ..." when the worker sets isError.
#
# Matching on text is not ideal; a structured signal would be better. It is
# pinned by a test that builds a REAL dynamic tool against a failing pool and
# asserts these predicates catch its output, so a wording change in agent_core
# fails loudly here instead of silently disabling the handback.
_FAILURE_MARKERS = (" call failed:", " returned an error:")


def is_worker_failure(result: str | None) -> bool:
    """Did a worker tool call fail, as opposed to return an empty answer?

    The distinction is the whole point: N empty polls are normal, N failed
    polls mean the operator should look at the link.
    """
    if not result:
        # An empty string is a poll that returned nothing, not one that
        # failed. Treating it as failure would hand back on the normal case.
        return False
    return any(marker in result for marker in _FAILURE_MARKERS)


def poll_failure_question(tool: str, count: int, last_result: str) -> str:
    """What to tell the operator when polling keeps failing.

    Names the worker and the command that diagnoses it, because the useful
    next action is checking whether the machine hosting that worker is still
    answering -- not retrying the poll.
    """
    worker = tool.split("_", 1)[0]
    tail = (last_result or "").strip().splitlines()
    detail = tail[-1][:200] if tail else "(no detail)"
    return (
        f"I've stopped polling: `{tool}` failed {count} times in a row.\n\n"
        f"Last error: {detail}\n\n"
        f"That usually means the `{worker}` worker's link is degraded or its "
        f"host has stopped answering, not that there is nothing to report. "
        f"`/worker list` shows whether `{worker}` is still reachable and which "
        f"endpoint it is on; `/worker reload {worker}` reconnects it.\n\n"
        f"How do you want to proceed?"
    )


REQUEST_WORKER = "request_worker"


def request_worker_schema(workers) -> dict | None:
    """The tool the model uses to ask for a worker that is not loaded.

    `workers` is WorkerManager.status(). None when there is nothing to ask for.
    Without this the model has no call to make for an unloaded worker, since
    only loaded workers' tools are in its schema.
    """
    unloaded = [w for w in workers if not w.loaded]
    if not unloaded:
        return None
    listed = ", ".join(
        f"{w.name} ({', '.join(w.capability_tags)})" if w.capability_tags else w.name
        for w in unloaded)
    return {"type": "function", "function": {
        "name": REQUEST_WORKER,
        "description": (
            "Ask the operator to load a worker whose tools you need. Ends your "
            "turn; the operator decides. Call this when the task needs one of "
            "these workers, instead of working around it with other tools. "
            f"Not loaded: {listed}."),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "enum": [w.name for w in unloaded]},
                "why": {"type": "string",
                        "description": "What you will use it for, in one sentence."},
            },
            "required": ["name", "why"],
        },
    }}


def request_worker_problem(name, workers) -> str | None:
    """What to tell the model when its request cannot go to the operator."""
    if any(w.loaded and w.name == name for w in workers):
        return f"The {name} worker is already loaded. Call its {name}_* tools."
    unloaded = [w.name for w in workers if not w.loaded]
    if name in unloaded:
        return None
    return (f"No worker named {name!r}. Workers you can ask for: "
            f"{', '.join(unloaded) or 'none'}.")


def request_worker_question(name: str, why) -> str:
    """What the operator sees. Also what the model has to go on after
    "continue", since its reasoning is not kept between turns."""
    reason = f"Why: {why.strip()}\n\n" if isinstance(why, str) and why.strip() else ""
    return (f"I need the `{name}` worker, and it is not loaded.\n\n{reason}"
            f"Run `/worker load {name}`, then tell me to continue.")


def normalize_class(name: str) -> str:
    """smali `Lsg/vp/Foo$Bar;` -> dotted `sg.vp.Foo$Bar`; dotted passes through."""
    if not name:
        return name
    n = name.strip()
    if n.startswith("L") and n.endswith(";") and "/" in n:
        n = n[1:-1].replace("/", ".")
    return n


def _simple_name(dotted: str) -> str:
    return dotted.rsplit(".", 1)[-1]


def _pattern_stem(pattern: str) -> str:
    """The bare class-name portion of a grep pattern, so a qualified pattern
    compares against a class simple name. gemma greps in either form — bare
    (`OMTG_DATAST_001_SQLite`) or fully-qualified smali/dotted
    (`Lsg/vp/.../OMTG_DATAST_001_SQLite`, `...SQLite;`, `sg....SQLite`). Without
    this, the qualified form never matched a simple name and disambiguation
    silently didn't fire (smoke test 1)."""
    p = (pattern or "").strip().rstrip(";")
    return p.rsplit("/", 1)[-1].rsplit(".", 1)[-1]


async def _rows_from(result: str, capture_store) -> list:
    try:
        d = json.loads(result)
    except (TypeError, ValueError):
        return []
    if isinstance(d, dict) and isinstance(d.get("rows"), list):
        return d["rows"]
    ref = None
    if isinstance(d, dict):
        ref = (d.get("captured") or {}).get("ref") or d.get("ref")
    if ref and capture_store is not None:
        rec = await capture_store.get(ref)
        if rec and rec.get("body"):
            try:
                inner = json.loads(rec["body"])
                if isinstance(inner, dict) and isinstance(inner.get("rows"), list):
                    return inner["rows"]
            except (TypeError, ValueError):
                return []
    return []


async def candidate_classes(result: str, pattern: str, *, capture_store=None) -> set[str]:
    """Distinct dotted class names referenced in a grep result whose simple name
    contains `pattern`. Scans L...; tokens across each row (class/insn/match)."""
    out: set[str] = set()
    stem = _pattern_stem(pattern)
    if not stem:            # empty pattern must not match everything
        return out
    for row in await _rows_from(result, capture_store):
        blob = json.dumps(row) if not isinstance(row, str) else row
        for tok in _LTOKEN.findall(blob):
            dotted = normalize_class(tok)
            # Pure "contains" extraction, per the documented interface. NOTE: the
            # brief's sample used the same `pattern in simple` test but its
            # broad-grep test expected set() for a lone framework class — a self-
            # contradiction. Framework-noise filtering is NOT this function's job;
            # it belongs at the downstream near_duplicate >=2 gate (Task 3), where a
            # lone framework class (1 candidate) never arms disambiguation. Keeping
            # this a dumb extractor avoids silently dropping exact-name app searches
            # (e.g. `grep MainActivity` must still yield the MainActivity class).
            if stem in _simple_name(dotted):
                out.add(dotted)
    return out


def _common_prefix(names: list[str]) -> str:
    return os.path.commonprefix(names)


def near_duplicate(candidates: set[str], pattern: str) -> bool:
    """≥2 candidates that are variants of EACH OTHER: a shared stem that contains
    the pattern and is most of every simple name (guards against unrelated classes
    that merely share a short token, e.g. User*)."""
    simples = [_simple_name(c) for c in candidates]
    if len(set(simples)) < 2:
        return False
    stem = _common_prefix(simples)
    if _pattern_stem(pattern) not in stem:
        return False
    return all(len(stem) >= 0.6 * len(s) for s in simples)


def disambig_question(cls: str, candidates: set[str]) -> str:
    listed = _format_candidate_list(candidates)
    return (f"I'm about to dig into `{_simple_name(cls)}`, but the search referenced "
            f"{len(candidates)} closely-related classes: {listed}. Which is the target?")


def spin_question(name: str, arguments: dict, repeats: int, last_result: str,
                  candidates: set[str]) -> str:
    base = (f"I've re-run `{name}({_fmt_args(arguments)})` {repeats}× with the same "
            f"result (`{last_result[:80]}`) and I'm stuck.")
    if candidates:
        base += f" That search referenced: {_format_candidate_list(candidates)}."
    return base + " Which should I dig into, or how would you like me to proceed?"


def _format_candidate_list(candidates: set[str]) -> str:
    """Backtick-list candidate simple names, annotating a nested class `X$Y` as an
    inner class of `X` when `X` is also a candidate — so the operator can see it's a
    parent/child nesting (e.g. `BadEncryption` + `BadEncryption$1`), not sibling
    variants like `_SQLite_Encrypted` / `_SQLite_Not_Encrypted`."""
    simples = {_simple_name(c) for c in candidates}
    parts = []
    for c in sorted(candidates):
        s = _simple_name(c)
        parent = s.split("$", 1)[0] if "$" in s else ""
        if parent and parent != s and parent in simples:
            parts.append(f"`{s}` (inner class of `{parent}`)")
        else:
            parts.append(f"`{s}`")
    return ", ".join(parts)


def _fmt_args(arguments: dict) -> str:
    return ", ".join(f'{k}="{v}"' for k, v in (arguments or {}).items())
