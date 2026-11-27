"""RepeatGuard: no-progress tool-call loop detection.

Keys on the actual pathology observed in a live OMTG-SQLite run — the model
re-issued the *same* tool call and got the *same* (often empty) result dozens
of times, burning the whole tool-call budget. Legit re-polls (same call,
*different* result) must NOT be penalized.
"""
from pare.repeat_guard import RepeatGuard


def test_distinct_calls_are_never_flagged():
    g = RepeatGuard()
    assert g.should_run("static_grep_smali", {"pattern": "A"}) is True
    assert g.record("static_grep_smali", {"pattern": "A"}, "1 match") == "1 match"
    assert g.should_run("static_grep_smali", {"pattern": "B"}) is True
    # different args → a fresh call, returned verbatim, no note
    assert g.record("static_grep_smali", {"pattern": "B"}, "0 matches") == "0 matches"


def test_identical_call_and_result_gets_a_soft_note():
    g = RepeatGuard(soft_after=1, hard_after=3)
    g.record("static_grep_smali", {"pattern": "X"}, "0 matches")
    # second identical (call, result) is the first repeat → note appended
    annotated = g.record("static_grep_smali", {"pattern": "X"}, "0 matches")
    assert annotated.startswith("0 matches")
    assert "repeat-guard" in annotated
    assert len(annotated) > len("0 matches")


def test_hard_limit_short_circuits_without_running():
    g = RepeatGuard(soft_after=1, hard_after=3)
    for _ in range(3):
        assert g.should_run("static_grep_smali", {"pattern": "X"}) is True
        g.record("static_grep_smali", {"pattern": "X"}, "0 matches")
    # count has reached hard_after → further identical calls must not execute
    assert g.should_run("static_grep_smali", {"pattern": "X"}) is False
    blocked = g.blocked("static_grep_smali", {"pattern": "X"})
    assert "repeat-guard" in blocked


def test_changed_result_resets_baseline_poll_case():
    """read_hook_events-style poll: same call, but once data arrives the result
    changes. The changed result resets the guard — no note, never blocked."""
    g = RepeatGuard(soft_after=1, hard_after=3)
    g.record("read_hook_events", {"session_id": "s"}, "0 events")
    g.record("read_hook_events", {"session_id": "s"}, "0 events")  # repeat → would soft-note
    # now the poll finally returns data — different result resets to a clean baseline
    fresh = g.record("read_hook_events", {"session_id": "s"}, "1 event: plaintext=hunter2")
    assert fresh == "1 event: plaintext=hunter2"
    assert "repeat-guard" not in fresh
    assert g.should_run("read_hook_events", {"session_id": "s"}) is True


def test_call_count_trigger_blocks_wobbling_results():
    """The exact same call whose result flips between a couple of values (the
    real 6x grep flipped 0<->1 rows) evades the result-aware streak but must
    still be hard-blocked once it has been issued call_ceiling times."""
    g = RepeatGuard(soft_after=1, hard_after=3, call_ceiling=5)
    wobble = ["0 matches", "1 match"]
    for i in range(5):
        assert g.should_run("static_grep_smali", {"pattern": "X"}) is True
        g.record("static_grep_smali", {"pattern": "X"}, wobble[i % 2])
    # 5 identical calls issued this turn — no result-streak ever reached 3, but
    # the call-count ceiling fires anyway.
    assert g.should_run("static_grep_smali", {"pattern": "X"}) is False
    assert "5 times" in g.blocked("static_grep_smali", {"pattern": "X"})


def test_poll_under_ceiling_is_never_blocked():
    """A re-poll that stays under the call ceiling and eventually returns data
    is never blocked (poll-safety preserved after adding the call-count trigger)."""
    g = RepeatGuard(soft_after=1, hard_after=3, call_ceiling=5)
    for _ in range(3):  # 3 empty polls, under the ceiling of 5
        assert g.should_run("read_hook_events", {"session_id": "s"}) is True
        g.record("read_hook_events", {"session_id": "s"}, "0 events")
    fresh = g.record("read_hook_events", {"session_id": "s"}, "1 event: secret")
    assert "repeat-guard" not in fresh
    assert g.should_run("read_hook_events", {"session_id": "s"}) is True


def test_signature_is_argument_order_independent():
    g = RepeatGuard(soft_after=1, hard_after=3)
    g.record("t", {"a": 1, "b": 2}, "r")
    annotated = g.record("t", {"b": 2, "a": 1}, "r")  # same args, different key order
    assert "repeat-guard" in annotated


def test_tripped_fires_once_per_signature():
    g = RepeatGuard(soft_after=1, hard_after=3, call_ceiling=5)
    for _ in range(3):
        g.record("static_grep_smali", {"pattern": "X"}, "0 matches")
    # now hard-blocked
    assert g.should_run("static_grep_smali", {"pattern": "X"}) is False
    assert g.tripped("static_grep_smali", {"pattern": "X"}) is True   # first time
    assert g.tripped("static_grep_smali", {"pattern": "X"}) is False  # only once
    # a different, non-blocked signature never trips
    assert g.tripped("static_grep_smali", {"pattern": "Y"}) is False


def test_a_dispatch_handle_is_immune_to_argument_mutation():
    """O1 at the guard layer. The handle takes its key ONCE, so a caller
    that mutates the argument dict across the tool `await` -- which
    `agent_core/workers/risk_pool.py:499-500` does, in place and with no
    copy, for every artifact-producing tool -- still gets a guard that
    counts.

    The loop below is the row's own measurement: eight identical calls,
    injecting between `should_run` and `record` exactly as the library does.
    Pre-fix this never once returned False.
    """
    from pare.repeat_guard import RepeatGuard

    guard = RepeatGuard()
    blocked_at = None
    for i in range(8):
        args = {"duration_s": 5}            # fresh dict per call, as the wire gives
        d = guard.dispatch("console_capture", args)
        if not d.should_run():
            blocked_at = i
            break
        args["project_slug"] = "proj-abc123"          # risk_pool's injection
        args["expected_drive_id"] = "2f1a9c6e-0000-4000-8000-000000000000"
        d.record("0 bytes captured")

    assert blocked_at is not None, (
        "eight identical calls and the guard never blocked")
    assert blocked_at <= guard.call_ceiling, (
        f"blocked at call {blocked_at}, later than the ceiling "
        f"{guard.call_ceiling}")


def test_the_single_shot_form_is_the_one_that_cannot_survive_mutation():
    """States the LIMIT of the fix, as a test rather than a comment, so it
    cannot quietly stop being true.

    `RepeatGuard.should_run(name, args)` and friends take the key when
    called, which is correct for a caller whose dict is stable and WRONG
    across a mutating dispatch. That is why `dispatch()` exists and why
    `pare/agent.py` uses it. This test pins the hazard so that anyone who
    later routes a mutating caller through the single-shot form sees a test
    describing exactly what they just did, instead of a guard that silently
    stops counting.
    """
    from pare.repeat_guard import RepeatGuard

    guard = RepeatGuard()
    for _ in range(8):
        args = {"duration_s": 5}
        assert guard.should_run("console_capture", args) is True
        args["project_slug"] = "proj-abc123"
        guard.record("console_capture", args, "0 bytes captured")

    # Still True after eight calls: the pre-injection key is never written.
    assert guard.should_run("console_capture", {"duration_s": 5}) is True
    # And the post-injection key is the one that accumulated.
    post = {"duration_s": 5, "project_slug": "proj-abc123"}
    assert guard.should_run("console_capture", post) is False


def test_the_signature_function_is_total():
    """A key function that raises removes the guard entirely: no entry is
    stored, so every later identical call misses and nothing is ever
    blocked. Found by the `o1` reviewer dispatch, whose stated reason was
    wrong -- it argued `RecursionError` escapes because it is "a
    BaseException, not an Exception subclass", and `RecursionError` IS an
    `Exception` (RecursionError -> RuntimeError -> Exception) -- but the
    narrow point survives: it is neither `TypeError` nor `ValueError`, so it
    DID escape the old tuple.

    NOT reachable through the wire path, and the test says so rather than
    implying a live hole: the model's arguments are produced by
    `json.loads`, which hits the same recursion limit first. Measured, 5000
    levels serialises fine and 20000 raises in BOTH directions, so no depth
    both survives parsing and breaks the key.
    """
    from pare.repeat_guard import RepeatGuard, _signature

    deep = {"a": None}
    for _ in range(20_000):
        deep = {"n": deep}

    sig = _signature("tool", deep)          # must not raise
    assert sig.startswith("tool\x00")

    # And the guard built on it still counts, which is the property that
    # actually matters -- a raising key function silently disables blocking.
    guard = RepeatGuard()
    blocked_at = None
    for i in range(8):
        d = guard.dispatch("tool", deep)
        if not d.should_run():
            blocked_at = i
            break
        d.record("same")
    assert blocked_at is not None, "a repeating call was never blocked"
