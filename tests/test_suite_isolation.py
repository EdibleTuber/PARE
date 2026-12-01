"""Q9 regression — no test may reach the bench Pi.

THE INVARIANT. Running the suite must not depend on whether a remote host
is powered on. `pare/tui/app.py:413` `_build_uart_pane()` resolves the UART
pane's console source through `hardware_endpoint()` (`:121-150`), which
falls back to the `hardware` entry's `endpoint` in `workers.yaml` when
`PARE_TUI_HARDWARE_ENDPOINT` is unset. That entry names the real bench Pi,
so with no isolation every test that mounts the app builds a REAL
`McpConsoleSource` against it.

The cost when it was not isolated, measured and recorded on Q9's row: a
full run gave 65 failed / 583 passed, versus 3 failed / 660 passed /
7 skipped in 71.84s with one env var set. One variable, 62 failures, and an
hour-plus run down to 72 seconds. A single case went 61.7s FAIL to 3.66s
PASS. The suite could not be used as a verification gate, which is what
blocked every fix round in this audit.

THIS IS NOT A PRODUCT DEFECT. Resolving from `workers.yaml` is correct,
documented production behaviour (`app.py:128-133`). The defect was that the
suite had no isolation seam.

WHY `PARE_WORKERS_YAML_PATH` AND NOT `PARE_TUI_HARDWARE_ENDPOINT`. Q9's row
offers either, and **one of the two is actively harmful** -- said here
because the row does not say it. `hardware_endpoint` step 1 treats ANY
non-empty value as the operator's explicit choice, so pointing it at a
harmless-looking dead port does not isolate anything: it selects a real
`McpConsoleSource`, whose `start` then waits on `self._ready` forever
(finding A3). MEASURED during the fix phase: that mistake turned a
75-second suite into a 15-minute timeout that was killed with no output.
`PARE_WORKERS_YAML_PATH` pointed at an absent file is the safe lever,
because `hardware_endpoint` is deliberately lenient about an unreadable
file and returns `None`, which selects `FakeConsoleSource`.
"""
from __future__ import annotations

import os
from pathlib import Path

import pare
from pare.tui.app import hardware_endpoint

#: The checkout, resolved the same way `hardware_endpoint` resolves it when
#: no override is set (`app.py:147`).
REPO_ROOT = Path(pare.__file__).resolve().parents[1]


def test_the_suite_resolves_no_hardware_endpoint():
    """The property, asserted on the real process environment rather than on
    a constructed mapping -- the point is that the AMBIENT environment every
    test inherits is already isolated, so a test that forgets to monkeypatch
    still cannot dial the bench."""
    assert hardware_endpoint(os.environ) is None, (
        "a test could reach real hardware: "
        f"{hardware_endpoint(os.environ)!r}")


def test_the_isolation_is_not_vacuous():
    """THE CONTROL, and the reason this file has two tests. Without it, the
    test above would pass for the wrong reason if `workers.yaml` were
    deleted, renamed, or emptied of its `hardware` entry -- the isolation
    would be gone and nothing would say so, because `hardware_endpoint` is
    lenient and answers `None` for a missing file either way.

    So: prove the unisolated resolution still finds a real endpoint. This
    asserts a RELATIONSHIP (isolated differs from unisolated) and not the
    bench Pi's address, which is infrastructure and may legitimately
    change.
    """
    unisolated = hardware_endpoint({}, repo_root=REPO_ROOT)
    assert unisolated, (
        "workers.yaml no longer names a hardware endpoint, so "
        "test_the_suite_resolves_no_hardware_endpoint can no longer fail "
        "and has stopped testing anything -- fix this file, do not delete it")
    assert unisolated != hardware_endpoint(os.environ)


def test_a_mounted_app_gets_a_fake_console_source():
    """One layer down from the resolver: what the isolation is FOR is that
    `_build_uart_pane` chooses the fake. Asserted through the pane's own
    `fake` flag, which is the same datum the status bar reports, so this
    also pins that the operator would be told."""
    from pare.tui.app import PareTUI

    app = PareTUI(Path("/nonexistent/pare.sock"), "chan-1", "/tmp")
    pane = app._build_uart_pane()
    assert pane.fake, (
        "the UART pane is backed by a real McpConsoleSource under the "
        "suite's default environment")
