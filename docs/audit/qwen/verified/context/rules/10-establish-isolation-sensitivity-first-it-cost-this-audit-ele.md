# REUSABLE — establish isolation-sensitivity FIRST; it cost this audit eleven days


The recorded baseline (`findings.md`, "Tests", written 2026-11-15) said 65 failures were
"all pre-existing" and pointed at the agent_core 1.10→1.13 bump of 2026-11-07. That
attribution was never tested and it was wrong. agent_core is irrelevant.

Three measurements settled it, in this order, with no theorising in between:

1. **Run ONE failing test alone.** It still failed (61.7s). That single measurement
   eliminates the entire test-interaction and leaked-global-state hypothesis space.
2. **Run a BARE library app in the same venv.** A minimal Textual 8.2.8 app entered
   `run_test()` in **0.01s**, which clears Textual, the venv and the environment, and
   localises the fault to PARE's own app.
3. **Change ONE variable.** `PARE_WORKERS_YAML_PATH=/dev/null` flipped the test from
   61.7s FAIL to 3.66s PASS, and the full suite from 65 failures to 3.

RULE: a recorded baseline is a hypothesis with a timestamp, exactly like a claim about
deployed state. "All pre-existing" plus a plausible nearby dependency bump is the shape
of an untested attribution. Before accepting any multi-failure baseline, run one case
alone, and run a bare instance of the framework it blames.
