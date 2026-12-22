# Rename `pare-static-mcp` to `pare-apk-mcp`

**Date:** 2026-12-21
**Status:** approved by Shane, 2026-12-21
**Repos:** `pare-static-mcp` (becomes `pare-apk-mcp`), `PARE`

## Why

The worker is named for a technique, but every tool in it works on an Android APK.
A firmware worker is planned next and is also static analysis, so `static` would
describe both. Workers whose job is opening one kind of file are named for that
file: `apk`, `firmware`, and later an iOS worker.

## Goals

- The worker, package, command, settings and tool prefix all say `apk`.
- No live code, config, prompt or doc refers to the old names.
- Tool behavior, arguments, output and risk tiers do not change.

## Non-goals

- The firmware worker and the iOS worker. Each gets its own design.
- `static_analyze`, which is a PARE tool for `apk_re_agents`, not part of this worker.
- Rewriting dated specs, plans or audit files. They are historical records.
- Fixing other bugs in the worker.

## Approaches

1. **Change only the `static:` key in `workers.yaml`.** This renames the tool prefix,
   but the package, command and tool descriptions keep the old name.
2. **Full rename with no aliases (chosen).** Both repos switch together. There is one
   operator, so there is nobody to keep old names working for.
3. **Full rename with temporary aliases.** Both sets of schemas would be in the
   model's context, and it would have to choose between duplicates.

`android` was rejected because Frida also works on Android. `mobile` was rejected
because the worker has no iOS support.

## Names

| Now | After |
|---|---|
| repo and command `pare-static-mcp` | `pare-apk-mcp` |
| package `pare_static_mcp` | `pare_apk_mcp` |
| `workers.yaml` key `static` | `apk` |
| settings `PARE_STATIC_*` | `PARE_APK_*` |
| `static_load_apk` | `apk_load` |
| `static_extract_strings` | `apk_extract_dex_strings` |
| `static_<other>` | `apk_<other>` |

The other eight tools are `find_symbol`, `grep_smali`, `list_methods`,
`decompile_method`, `read_manifest`, `callers_of`, `paths_between` and
`reachable_sinks`. The prefix comes from the `workers.yaml` key
(`{worker.name}_{tool_name}` in agent_core's `tool_factory`), so only `load_apk` and
`extract_strings` change inside the worker.

## Changes

- **Worker:** package directory, `pyproject.toml`, server name, `contract.py`, handlers,
  settings, cross-references in descriptions and messages, tests, README. The README
  tool list is corrected from seven tools to ten.
- **PARE:** `workers.yaml`, `pare/prompts/system.md`, `pare/handback.py`, CI, live docs,
  `scripts/live_worker_lifecycle.py`, tests.
- **agent_core:** no required change. Two test files use the old names as examples.

Prose that uses "static" to mean the technique stays as it is.

## Constraints

- The two repos switch together. PARE cannot start the worker if only one has changed.
- The uncommitted checkout-relocation edits overlap with this work and are committed
  separately first.
- The PAL vault needs no edits. The only file there naming a `static_*` tool is a PARE
  chat log (searched 2026-12-21 for six of the ten names).

## Done when

- Both test suites pass.
- A search for the old names finds only dated records and `static_analyze`.
- The daemon loads `apk`, lists all ten tools, and `apk_load` opens a real APK.

## Left to the builder

Order of edits inside each repo, and test file names.
