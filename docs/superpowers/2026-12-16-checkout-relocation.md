# Checkout relocation: /mnt/secondary/projects/PARE → /home/edible/Projects/PARE

**Date:** 2026-12-16. **Type:** live-drift sweep after a physical drive move.

## What happened (measured 2026-12-16)

- `/mnt/secondary` no longer exists on this host.
- `/home/edible/Projects` now holds the whole constellation: `PARE`, `agent_core`,
  `PAL`, `apk_re_agents`, `inference_server`, and the worker repos
  `pare-{frida,static,mitm,hardware}-mcp` (measured with `ls`).
- The repo's `.venv` was rebuilt after the move: the editable-install `.pth` files
  in `site-packages` point at `/home/edible/Projects/...` sources, and
  `pare_worker_kit` is a regular install at v0.3.0 from the GitHub tag.

## History

Commit `af2e082` (2026-09-05) migrated `workers.yaml`'s machine-read paths from
`~/Projects/PARE` to `/mnt/secondary/projects/PARE`, and audit finding W15
(`docs/audit/findings.md`) records that the human-read `~/Projects/...` hints in
the same files were left behind. This move reverses `af2e082`: the `~/Projects/...`
install hints W15 flagged (`pare/commands/mitm.py:12-14`, the `workers.yaml`
comment hints, `docs/mitm-quickstart.md`, `tests/test_handback_schema.py:39`) are
correct again — they need no change.

## Live pointers swept this pass

- `workers.yaml` — three `command:` paths (operator edit)
- `scripts/live_worker_lifecycle.py:27` — `WORKERS_YAML`
- `deploy/systemd/pare-daemon.service:24-25` — `WorkingDirectory`, `ExecStart`
- `WORKERS.md:75` — the example command
- `QUICKSTART.md:49` — the quoted `command:` line for this host

## Deliberately not rewritten

- `docs/superpowers/plans/`, `docs/superpowers/specs/`, and `docs/audit/**` carry
  `/mnt/secondary/...` paths as dated records. They record where things stood when
  written; rewriting them corrupts provenance — the same ruling W15 applied to
  dated plans ("historical, not live pointers").
- `tests/test_worker_command.py:186` — a synthetic fixture simulating a stale
  `workers.yaml` spawn failure; deliberately stale, untouched.

## Still open (outside this repo tree — operator actions)

1. The deployed user unit `~/.config/systemd/user/pare-daemon.service` (and its
   host-only `manager-token.conf` drop-in, per `docs/audit/notes.md`) still carries
   the old `WorkingDirectory`/`ExecStart`. Install the updated
   `deploy/systemd/pare-daemon.service`, then `systemctl --user daemon-reload` and
   restart the daemon.
2. The audit harness tooling (`docs/audit/qwen/PROTOCOL.md:110`,
   `docs/audit/brief_template.md`) has old paths baked into live dispatch
   instructions. The audit owner should refresh these at the start of the next
   wave rather than have them rewritten by a code sweep.
3. Provenance claims in `docs/audit/notes.md` pinned to the old tree (the
   live-daemon pid 1560 check, the dist-info mtime check) can no longer be
   re-verified as written; the next wave must re-measure per PROTOCOL, not trust
   the ledger.
