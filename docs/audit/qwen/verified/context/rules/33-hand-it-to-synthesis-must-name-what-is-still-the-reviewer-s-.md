# REUSABLE — "hand it to synthesis" must name what is still the reviewer's job


Telling a reviewer not to predict machine measurements fixes fabrication and
creates deferral. Both are failures to read. The instruction has to carry its
own boundary: **defer only what is genuinely outside your reach, and a fact in
this repo — or in a sibling repo on the same disk — is inside it.**

**Measured instance (step 6c, 2026-11-26).** The 6c brief opened with three
kinds of fact the reviewer could not settle (path existence, binary presence,
any count), written in response to 3c and 3d, where it had twice asserted a
magnitude it had no way to obtain. It worked: nothing was fabricated. Then two
of its five findings were the new failure:

- **F5** deferred `PARE_AUDIT_DIR`'s default as a machine measurement. It is
  `pare/config.py:39-41`, nine lines of plain source in the repo it was
  reading, and the quickstart's claim MATCHES.
- **F4** deferred two of `/mitm`'s operator-visible strings because the
  behaviour lives in `pare-mitm-mcp`, "external code." That repo is at
  `/mnt/secondary/projects/pare-mitm-mcp`, W13 had already measured its
  contract, and both strings are at `daemon/launcher.py:184` and `:202`. Both
  claims are TRUE.

**The two-sided instruction, which is what later briefs should carry.** Say
what to hand over AND what handing over does not excuse:
"A value only a running machine can supply — a file mode, a process's uptime, a
duration, whether a path exists on a disk you cannot see — name it and hand it
to synthesis. **A value written in source you can open is not one of these,
including source in a sibling repository.** Before deferring, say where you
looked for it."

**Why it matters beyond tidiness.** A deferred claim costs a synthesis
measurement, which is the scarce resource — reviewers have no shell, so every
deferral lands on the one party that cannot parallelise. Three of the four
deferrals across 3c/3d/6c were readable, so the instruction as written was
moving work the wrong way down the pipeline.

**Facts for later steps (step 6c).** The three framework builtins the register
had left open are resolved: `search_capture` (`agent_core/capture/tools.py:10`,
`class SearchCapture(Tool)`), `read_capture` (`:44`) and `search_vault`
(`agent_core/tools/_framework.py:87`) are `agent_core.tools.base.Tool`
subclasses, NOT worker tools, so they never pass through
`tool_factory.py:52`'s prefixing and are correctly written bare everywhere.
PARE's own declarative set is FIVE, not three (**corrected 2026-11-27**):
`read_vault_doc`, `search_capture` and `read_capture` from the class-level
`tools` list at `pare/agent.py:98`, plus `static_analyze` and `publish_finding`
appended conditionally by `register_tools`. Counting `register_tools` alone
undercounts, and this register did so twice before the T4 dispatch caught it. The prefix convention IS stated in the
operator docs — `docs/frida-quickstart.md:25-26` and
`docs/mitm-quickstart.md:38-39` — and nowhere in `pare/prompts/system.md`.
`~/Projects` does not exist (measured); the sibling repos live under
`/mnt/secondary/projects/`. Claim counts for the three quickstarts, as checked:
frida 32, mitm 48, tui 22.
