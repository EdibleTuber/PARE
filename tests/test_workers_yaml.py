"""workers.yaml is the trust anchor: every loadable worker is declared here,
with an operator-set risk floor, before anything can connect it.

The autoload assertion doubles as a pin-version canary. WorkerSpec sets no
model_config, so pydantic's extra="ignore" means an agent_core older than
v1.8.0 drops the key silently and autoloads the worker anyway — a fail-open.
This test turns that into a loud failure.
"""
from pathlib import Path

from agent_core.workers.registry import WorkerRegistry

_WORKERS_YAML = Path(__file__).resolve().parent.parent / "workers.yaml"


def _reg():
    return WorkerRegistry.load(_WORKERS_YAML)


def test_hardware_is_declared_but_not_autoloaded():
    spec = _reg().get("hardware")
    assert spec.autoload is False
    assert spec.risk_default in ("low", "medium", "high", "critical")
    assert spec.capability_tags, "a catalog entry needs tags to be selectable"


def test_networked_workers_never_autoload():
    """The property, applied to every worker rather than a hardcoded list.

    A sleeping host does not refuse a connection -- it drops the SYN -- so an
    autoloading networked worker costs its FULL connect timeout at every daemon
    boot. The networked-workers spec makes autoload: false required for them,
    not merely advisable.
    """
    for spec in _reg().all():
        if spec.transport != "stdio":
            assert spec.autoload is False, (
                f"{spec.name} is networked ({spec.transport} -> {spec.endpoint}); "
                f"autoloading it costs its full connect timeout at every boot "
                f"whenever that host is asleep"
            )


def test_stdio_service_workers_autoload():
    """The narrower guard the previous version of this test was really for:
    don't silently switch off a worker that was deliberately made unconditional.

    frida is no longer in this list -- it moved to the laptop and is networked,
    so the test above governs it now. hardware is excluded because it is now
    networked (see test_networked_workers_never_autoload above); the flip
    landed 2026-09-20 (spec: 2026-09-20-bench-integration-design.md §5).
    """
    reg = _reg()
    for name in ("apk", "mitm"):
        spec = reg.get(name)
        assert spec.transport == "stdio", (
            f"{name} is no longer stdio; if it moved to another machine, it "
            f"belongs under test_networked_workers_never_autoload instead"
        )
        assert spec.autoload is True, (
            f"{name} must still connect at boot; mitm in particular was made "
            f"unconditional deliberately in e9edf9f"
        )


def test_every_declared_worker_has_a_risk_floor():
    for spec in _reg().all():
        assert spec.risk_default, spec.name


def test_hardware_declares_its_artifact_root_and_drive():
    spec = _reg().get("hardware")
    assert spec.artifact_root == "/mnt/bench-store"
    # The sentinel content on the drive (bench/INSTALL.md:157-159, recorded
    # after the 2026-09-27 swap). It is RE-READ FROM THE DRIVE at deploy
    # time, never typed from memory: a drive swap must change the yaml and
    # this pin together, and this test is what keeps them honest.
    assert spec.artifact_drive_id == "b2657680-9f16-4918-9195-ef3ba17da924"
    # Deliberately NOT declared in the yaml: with artifact_root set and the
    # transport streamable_http, the loader applies the parent's A2 default
    # (the endpoint's hostname) at load -- pin the defaulted value, not an
    # explicit declaration, which would drift.
    assert spec.artifact_host == "100.97.133.126"


def test_firmware_declares_its_artifact_root_and_drive():
    spec = _reg().get("firmware")
    assert spec.artifact_root == "/home/edible/pare-artifacts"
    # The worker reads its root from the environment, the daemon from the
    # yaml. If they differ, images land somewhere the daemon does not expect.
    assert spec.env["PARE_FW_ARTIFACT_ROOT"] == spec.artifact_root
    # A stdio worker has no endpoint to take the host from, so it is explicit.
    assert spec.artifact_host == "100.68.47.23"
    # Read back from .bench-store-id in that directory.
    assert spec.artifact_drive_id == "13166d81-4b82-45d0-9a5f-6521789b8593"
    assert spec.artifact_drive_id != _reg().get("hardware").artifact_drive_id


def test_stdio_commands_are_not_tied_to_one_checkout():
    """workers.yaml is shared by hosts that keep the checkout in different
    places. An absolute `command:` names one of them, and the worker then fails
    to spawn on every other. The daemon's cwd is the repo root, so a path
    relative to it works anywhere."""
    stdio = [s for s in _reg().all() if s.transport == "stdio"]
    assert stdio, "no stdio workers declared, so this checks nothing"
    absolute = {s.name: s.command for s in stdio if Path(s.command).is_absolute()}
    assert not absolute, f"tied to one host's checkout: {absolute}"
