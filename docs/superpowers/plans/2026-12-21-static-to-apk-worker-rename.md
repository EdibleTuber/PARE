# Static-to-APK Worker Rename Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rename `pare-static-mcp` to `pare-apk-mcp` and its tool prefix from `static_` to `apk_`, with no behavior change.

**Architecture:** agent_core builds tool names as `{workers.yaml key}_{tool}`, so the prefix changes in PARE and only two base names change in the worker. Each repo is changed in its own git worktree, because the running daemon uses the main checkouts through an editable install. A final cutover switches both together.

**Tech Stack:** Python 3.12, FastMCP, pare-worker-kit v0.3.0, pytest

**Spec:** `docs/superpowers/specs/2026-12-21-static-to-apk-worker-rename-design.md`

## Global Constraints

- Command and distribution `pare-apk-mcp`, package `pare_apk_mcp`, `workers.yaml` key `apk`, settings `PARE_APK_*`. `JADX_PATH` is unchanged.
- `load_apk` becomes `load`. `extract_strings` becomes `extract_dex_strings`. The other eight base names stay.
- No aliases. Arguments, output fields and `low` risk tiers stay as they are.
- `static_analyze`, `STATIC.` in descriptions, and "static" as the name of a technique stay.
- Do not edit dated files under `docs/superpowers/` or anything under `docs/audit/`.
- Do not merge, rename the GitHub repo or restart the daemon without Shane's go-ahead.

## Review Focus

- `handback.py` still lists an old tool name: the spin and wrong-class checks stop firing with no error. (Task 3)
- A tool description points to an old name: the model calls a tool that does not exist. (Task 2)
- An error message gives an old name when no APK is loaded. (Task 2)
- An old `PARE_STATIC_*` variable is set: it is ignored and the default applies. (Task 2)
- `static_analyze` is called while the `apk` worker is unloaded: it is not blamed on that worker. (Task 3)

## Running the suites

Baseline on 2026-12-21: worker 71 passed (110 s, with the MSTG APK and jadx), PARE 644 passed and 26 skipped (74 s). Run each suite as parallel processes. The part totals must add up to the baseline plus the tests this plan adds.

```bash
# worker, from its worktree
export PYTHONPATH=$PWD/src PARE_APK_TEST_APK=$HOME/Projects/bsides/off_the_leash/MSTG-Android-Java.apk
PY=$HOME/Projects/PARE/.venv/bin/python; pids=()
$PY -m pytest -q tests/integration & pids+=($!)
$PY -m pytest -q tests/unit/test_[a-f]*.py & pids+=($!)
$PY -m pytest -q tests/unit/test_[g-z]*.py & pids+=($!)
rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done; echo "rc=$rc"

# PARE, from its worktree
export PYTHONPATH=$HOME/Projects/pare-apk-worktree/src
PY=$HOME/Projects/PARE/.venv/bin/python; pids=()
mapfile -t A < <(find tests -name 'test_*.py' | sort | awk 'NR%2'); mapfile -t B < <(find tests -name 'test_*.py' | sort | awk 'NR%2==0')
$PY -m pytest -q "${A[@]}" & pids+=($!)
$PY -m pytest -q "${B[@]}" & pids+=($!)
rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done; echo "rc=$rc"
```

---

### Task 1: Commit the checkout-relocation edits and create worktrees

**Files:** existing edits in `QUICKSTART.md`, `WORKERS.md`, `workers.yaml`, `deploy/systemd/pare-daemon.service`, `scripts/live_worker_lifecycle.py`, plus `docs/superpowers/2026-12-16-checkout-relocation.md`

**Interfaces:**
- Produces: PARE branch `chore/checkout-relocation`; worktrees `~/Projects/pare-apk-worktree` (worker) and `~/Projects/pare-rename-worktree` (PARE), both on branch `feat/rename-static-to-apk`

- [ ] **Step 1:** Run `git diff` on the five files. Expected: only `/mnt/secondary/projects` to `/home/edible/Projects` path changes. Stop and ask about anything else.
- [ ] **Step 2:** In PARE, run `git switch -c chore/checkout-relocation`, `git add` those six files by name, and commit as `chore: update paths after the checkout move`. Leave the audit files and `output.txt` alone.
- [ ] **Step 3:** Commit this plan and its spec on the same branch as `docs: design and plan for the apk worker rename`.
- [ ] **Step 4:** Create the worktrees:

```bash
git -C ~/Projects/pare-static-mcp worktree add ~/Projects/pare-apk-worktree -b feat/rename-static-to-apk
git -C ~/Projects/PARE worktree add ~/Projects/pare-rename-worktree -b feat/rename-static-to-apk chore/checkout-relocation
```

### Task 2: Rename the worker

**Files (in `~/Projects/pare-apk-worktree`):**
- Move: `src/pare_static_mcp/` to `src/pare_apk_mcp/` with `git mv` (the inner `apk/` package stays)
- Move: `tests/unit/test_load_apk.py` to `test_load.py`, `test_extract_strings.py` to `test_extract_dex_strings.py`
- Modify: `pyproject.toml`, `README.md`, `src/pare_apk_mcp/{server,config,contract,tools}.py`, `apk/{loader,symbols,decompile,sink_match}.py`, all tests that import the package, `tests/fixtures/locate.py`

**Interfaces:**
- Produces: `pare_apk_mcp.contract.TOOL_SPECS`; handlers `async load(path: str) -> str` and `async extract_dex_strings(filter: str = "") -> str` in `pare_apk_mcp.tools`; console script `pare-apk-mcp = "pare_apk_mcp.server:main"`

- [ ] **Step 1:** In `tests/unit/test_contract.py`, change the import to `pare_apk_mcp.contract`, put `load` and `extract_dex_strings` in `EXPECTED`, and add:

```python
import json
import re

def test_descriptions_use_current_tool_names():
    names = {f"apk_{s.name}" for s in TOOL_SPECS}
    for s in TOOL_SPECS:
        assert "static_" not in s.description, s.name
        assert set(re.findall(r"\bapk_[a-z_]+", s.description)) <= names, s.name

async def test_no_apk_error_names_the_load_tool(monkeypatch):
    from pare_apk_mcp import tools
    from pare_apk_mcp.apk import state
    monkeypatch.setattr(state, "CURRENT", None)
    out = json.loads(await tools.read_manifest())
    assert out["error"] is True
    assert "apk_load" in json.dumps(out)

def test_old_settings_are_ignored(monkeypatch):
    from pare_apk_mcp.config import load_config
    monkeypatch.setenv("PARE_STATIC_JADX_TIMEOUT", "7")
    monkeypatch.delenv("PARE_APK_JADX_TIMEOUT", raising=False)
    assert load_config().jadx_timeout_s == 120
    monkeypatch.setenv("PARE_APK_JADX_TIMEOUT", "9")
    assert load_config().jadx_timeout_s == 9
```

- [ ] **Step 2:** Run that file. Expected: FAIL, `No module named 'pare_apk_mcp'`.
- [ ] **Step 3:** Move the package and update imports, the two handler names, their error prefixes, the `FastMCP` name, the console script, wheel path, settings and the `pare-apk-` temp prefix. The no-APK message becomes `no APK loaded - call apk_load first`.
- [ ] **Step 4:** Update tool names inside `contract.py` descriptions and the hint in `tools.py`. Change `PARE_STATIC_TEST_APK` to `PARE_APK_TEST_APK` in the fixtures.
- [ ] **Step 5:** Update the README: new names and settings, and a tool table with all ten tools (add `callers_of`, `paths_between`, `reachable_sinks`; change "seven" to "ten").
- [ ] **Step 6:** Run the full worker suite. Expected: `rc=0`, 74 passed in total, no skips.
- [ ] **Step 7:** Run `git grep -nE 'static_[a-z]|pare[-_]static|PARE_STATIC|\bload_apk\b|\bextract_strings\b'`. Expected: only `test_contract.py`, where the new tests name the old forms.
- [ ] **Step 8:** Commit as `refactor!: rename pare-static-mcp to pare-apk-mcp`.

### Task 3: Rename PARE's references

**Files (in `~/Projects/pare-rename-worktree`):**
- Modify: `workers.yaml:71-79`, `pare/handback.py:16-17`, `pare/prompts/system.md:142,177`, the comment at `pare/agent.py:714-719`, `.github/workflows/test.yml:35`, `QUICKSTART.md`, `WORKERS.md`, `scripts/live_worker_lifecycle.py`, `scripts/smoke_worker_commands.py`
- Test: `tests/test_{handback,handback_schema,handle_chat,pin_validation_zero_validated_guard,repeat_guard,risk_overrides_coverage,step4_operator_surface,system_prompt,unloaded_worker_handback,workers_yaml,workers_yaml_no_probe}.py`

**Interfaces:**
- Consumes: `pare_apk_mcp.contract.TOOL_SPECS` from Task 2

- [ ] **Step 1:** In `tests/test_handback_schema.py`, make `_registered_tool_specs` import `pare_apk_mcp.contract`, register its tools as `f"apk_{spec.name}"`, and name `pare-apk-mcp` in the skip reason. The existing tests there check every handback name against the real contracts.
- [ ] **Step 2:** Run that file. Expected: FAIL, because `COMMIT_TOOLS` and `NAME_SEARCH_TOOLS` still hold `static_*` names.
- [ ] **Step 3:** Replace the `static_` prefix with `apk_` in `COMMIT_TOOLS` and `NAME_SEARCH_TOOLS`. Run the file again. Expected: PASS.
- [ ] **Step 4:** Change the `workers.yaml` key to `apk`, its command to `/home/edible/Projects/PARE/.venv/bin/pare-apk-mcp`, and its comments. Keep `risk_default`, `autoload` and tags.
- [ ] **Step 5:** Update the other files listed above. In `_CONTRACT_MODULES`, use `"apk": "pare_apk_mcp.contract"`. In the CI workflow, use `"pare-apk-mcp @ git+https://github.com/EdibleTuber/pare-apk-mcp.git"`.
- [ ] **Step 6:** In `tests/test_unloaded_worker_handback.py`, change `static_grep_smali` to `apk_grep_smali`. Leave `test_declarative_tool_is_not_attributed_to_a_worker` as it is: it guards against any worker prefix that overlaps a built-in tool. Reword the `agent.py` comment to say the overlap existed when the worker was named `static`.
- [ ] **Step 7:** Run the full PARE suite. Expected: `rc=0`, 644 passed and 26 skipped in total.
- [ ] **Step 8:** Run `git grep -nE "static_[a-z*]|pare[-_]static|[\"'\`]static[\"'\`]|worker (un)?load static" -- ':!docs'`. Expected: only `static_analyze`, the `static` worker in the test kept by Step 6, and the reworded comment.
- [ ] **Step 9:** Commit as `refactor!: use the renamed apk worker`.

### Task 4: Cutover

**Files:** none in the repos; this changes the installed worker, the GitHub repo and the running daemon.

- [ ] **Step 1:** Show Shane both diffs and test results. Ask for go-ahead to push, open PRs, rename the GitHub repo and restart the daemon.
- [ ] **Step 2:** Run `gh repo rename pare-apk-mcp --repo EdibleTuber/pare-static-mcp`, update the worker's `origin` URL, then push both branches and open both PRs. The worker PR merges first: PARE's CI installs the worker from `main`, so it fails until then. Shane merges both.
- [ ] **Step 3:** Stop the daemon with `systemctl --user stop pare-daemon`. Remove both worktrees with `git worktree remove`. Update both main checkouts to the merged `main`, keeping the uncommitted audit files.
- [ ] **Step 4:** Move `~/Projects/pare-static-mcp` to `~/Projects/pare-apk-mcp`. Its own `.venv` has absolute paths, so recreate it if it is still used. In PARE's venv, run `pip uninstall -y pare-static-mcp` and `pip install -e ~/Projects/pare-apk-mcp`.
- [ ] **Step 5:** Start the daemon. In PARE, `/worker list` shows `apk` loaded with ten tools and no `static`.
- [ ] **Step 6:** Ask PARE to load `~/Projects/bsides/off_the_leash/MSTG-Android-Java.apk`, giving the full `/home/edible/...` path because the worker does not expand `~`. Expected: an `apk_load` call that returns the package name.

**Rollback:** check out the previous commits in both repos, reinstall the worker under its old name, and restart the daemon.
