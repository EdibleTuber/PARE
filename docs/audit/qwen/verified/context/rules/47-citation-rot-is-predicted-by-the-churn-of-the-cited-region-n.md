# REUSABLE — citation rot is predicted by the CHURN of the cited region, not the age of the citation


Measured across this audit, with both outcomes in the same package and the same
dependency version (agent_core 1.13.0):

**Rotted** — all into `agent_core/workers/risk_pool.py`, a large file under
active change, plus one into `agent_core/agent.py`:
- `pare/tui/widgets/approval.py:34` cites `risk_pool.py:409-414` for the gate's
  accepted decision set; that span is now a comment about `or {}` collapsing
  falsy non-dicts in tier normalization. Real gate: `:513-521`.
- `approval.py:37` cites `risk_pool.py:481-482` for the critical re-check; that
  span is now an f-string about an undeclared `artifact_drive_id`. Real
  re-check: `:586-587`.
- `pare/agent.py:571-573` cites `agent_core/agent.py:147`, which now names the
  opposite of what it claims (W9's fifth site).

**Survived** — all into small, stable, single-purpose methods:
- `pare/tui/app.py:815-816` → `agent_core/client.py:53`
  `assert self.writer is not None, "connect() before send()"` — EXACT.
- `approval.py:41-45` → `agent_core/adapters/cli.py:64-75` — exact.
- `pare/capture_store.py:108` → `capture/store.py:191-208` (`async def write`)
  and `:116` → `:210-214` (`async def get`) — both still exact after two minor
  bumps, 1.11.0 → 1.13.0, which an earlier note had PREDICTED would rot.

**The pattern.** Every rotted citation points into a file whose body is being
actively reworked; every surviving one points at a short method whose shape is
settled. Age is not the variable — the `capture_store.py` pair is among the
oldest and is intact, while `approval.py`'s pair broke on a single version
bump.

**Use it to prioritise, since replacing every line-number citation at once is
not worth it.** Convert to method names (or drop) the citations that point into
large, churning files — in this codebase that means `risk_pool.py` and
`agent_core/agent.py` above all. A citation into something like
`client.py`'s three-line `send` is cheap to leave alone, and naming the method
instead buys little.

**And check both questions separately when one is found stale**, because they
have very different consequences: does the cited LINE still hold what it is
cited for, and does the BEHAVIOUR still exist anywhere in that file? A rotted
pointer to a control that is intact is a documentation defect. A rotted pointer
to a control that is GONE is a security finding. Both of `approval.py`'s were
the former, and `risk_pool.py:586-587` turned out to be *stricter* than the
docstring's quoted code — it also rejects a whitespace-only justification.
