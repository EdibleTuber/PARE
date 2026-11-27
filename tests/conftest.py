"""Suite-wide isolation."""
import pytest


@pytest.fixture(autouse=True)
def _isolated_xdg_config_home(tmp_path_factory, monkeypatch):
    """PareTUI reads (and, on a theme change, writes) $XDG_CONFIG_HOME/pare/
    tui.json by default. Most tests construct it with that default, so point
    XDG_CONFIG_HOME at a tmp dir: no test may read or write the operator's
    real ~/.config."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path_factory.mktemp("xdg-config")))


@pytest.fixture(autouse=True)
def _no_bench_hardware(monkeypatch):
    """Q9: no test may dial the bench Pi.

    `hardware_endpoint` (pare/tui/app.py:121-150) falls back to the
    `hardware` entry's `endpoint` in `workers.yaml` when
    `PARE_TUI_HARDWARE_ENDPOINT` is unset, and that entry names the real
    bench Pi. Without this fixture every test that mounts the app builds a
    REAL `McpConsoleSource` against it, so the suite's result depends on
    whether a remote host is powered on -- measured at 65 failed / 583
    passed with the host down, versus 3 failed / 660 passed once isolated.
    Pinned by tests/test_suite_isolation.py.

    THE TWO LEVERS ARE NOT INTERCHANGEABLE, and the wrong one is worse than
    nothing. Setting `PARE_TUI_HARDWARE_ENDPOINT` to a dead port does NOT
    isolate: step 1 of the resolver takes any non-empty value as the
    operator's explicit choice, selects a real `McpConsoleSource`, and
    `start` then waits on `self._ready` forever (finding A3) -- a hang, not
    a failure. Measured: it turned a 75-second suite into a 15-minute
    timeout killed with no output. So the endpoint var is DELETED and the
    registry path is pointed at an absent file, which `hardware_endpoint`
    is deliberately lenient about and answers `None` for, selecting
    `FakeConsoleSource`.

    A test that wants a specific registry sets `PARE_WORKERS_YAML_PATH`
    itself; its own monkeypatch runs after this fixture and wins.
    """
    monkeypatch.delenv("PARE_TUI_HARDWARE_ENDPOINT", raising=False)
    monkeypatch.setenv("PARE_WORKERS_YAML_PATH", "/nonexistent/pare-workers.yaml")
