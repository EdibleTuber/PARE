"""PARE configuration: subclasses agent_core.config.BaseConfig with PARE-specific fields.

All settings read from PARE_* env vars using load_config with the "pare" agent name.
Defaults assume a local lab setup.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from agent_core.config import BaseConfig
from agent_core.config import load_config as _load_base_config


@dataclass
class PAREConfig(BaseConfig):
    """PARE-specific configuration. All BaseConfig fields are inherited; we only
    add fields PARE alone needs.

    The apk_re_agents_url points to the APK RE agents service endpoint (default
    assumes localhost on port 8000 in the local lab).
    """

    # The model on the inference server's re slot (P40), where PARE's requests
    # are meant to land. Must match that slot's loaded model or the manager
    # answers 409. Was gemma-4-26b-a4b until 2026-10-04, when the slot moved to
    # Qwen3.6-35B-A3B (gemma made tool errors in every run of an opencode
    # editing benchmark where Qwen3.6 made none; PARE's own loop was not
    # re-benchmarked). Nemotron Cascade 2 since 2026-12-23: Qwen3.6 moved to the
    # main slot as opencode's editor, and Nemotron won the P40 benchmark for
    # agent work (8-agent replay 375 s against 512 s). PARE's own loop was not
    # benchmarked on it. Env-overridable via PARE_MODEL.
    model: str = "nvidia_Nemotron-Cascade-2-30B-A3B-IQ4_XS"

    apk_re_agents_url: str = "http://127.0.0.1:8000"
    # Advertise static_analyze (the apk_re_agents coordinator) only when that
    # pipeline is part of this deployment. Default off: an always-registered tool
    # whose backend isn't running just hands the model a dead tool it reaches for
    # first and dead-ends on (connection refused).
    enable_apk_re_agents: bool = False
    workers_yaml_path: str = "workers.yaml"
    audit_dir: Path = field(
        default_factory=lambda: Path.home() / ".local" / "share" / "pare" / "audit"
    )
    project_marker: str | None = ".pare"

    # The workbench host (ArcticBase). Empty means "not configured", and
    # the daemon publishes nothing rather than defaulting to localhost --
    # a default that is right for one deployment and wrong for every other
    # one sends findings into a void that looks like success.
    arcticbase_url: str = ""


def load_config() -> PAREConfig:
    """Load PARE config from PARE_* environment variables."""
    return _load_base_config(PAREConfig, agent_name="pare")
