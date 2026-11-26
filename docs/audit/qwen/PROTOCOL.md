# The synthesis loop — operating protocol

For whoever runs the next dispatch, including a fresh session with none of the
conversation that produced this. Everything load-bearing is here or in the files it
names. Written 2026-11-26 at HEAD `e95bd3a`.

## What this is

A reviewer (a local model, via `opencode run`) adjudicates one surface and returns a
report. **Synthesis — you — re-adjudicates every claim against the repo, files what
survives, and records what did not.** You never inherit a reviewer's claim, including a
clean one. Roughly a third of filed reviewer findings this audit were refuted, re-filed
narrower, or reclassified; two of the audit's best findings came out of re-adjudicating
a report that said "no finding".

Product code is NOT changed. Findings are reported; fixes are the user's call.

## Running a dispatch

```
docs/audit/qwen/dispatch.sh <agent> <model> <brief-file> <return-file> [label]
```

**Always through this script.** It enforces the two things that cost ~8h45m to learn:

- **Serial only.** It refuses to start beside another `opencode run`. Every hang began
  under that condition; run alone, the mechanism works (measured: 37s trivial probe,
  exit 0; step 7b-i took 390s where two unprotected attempts at the same brief hung for
  ~1h and 1h14m).
- **Watchdog.** Zero bytes after 360s → kill and retry once. Content then no growth for
  1200s → kill. `opencode run` streams, so zero bytes means dead.

Launch it as the **foreground process of a background task**. `nohup ... &` inside a
background task does not survive that task's exit — the process group is killed.

The two slots: `reviewer-egpu` = `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL` (MoE, :8084);
`reviewer` = `local/Qwen3.8-27B-UD-Q6_K` (dense, :8081). Both carry `edit: "*": deny`
by design, so the report arrives in the RETURN — that is the integrity gate, not a
malfunction.

**They have no shell either.** Every `stat`/`umask`/`getent` a reviewer attempts
returns `Permission denied: shell` (observed, step 7c-i). So **never ask a reviewer
for a measurement** — ask it for the code path, and measure the machine yourself.
Step 7c-i's brief asked it to "run the read-only command that settles it" for a file
mode; it predicted instead, and the prediction was the one thing in its report that
was wrong.

## Writing a brief

Context goes in **by finding**, never as the whole register:

1. Point at `docs/audit/qwen/verified/context/INDEX.md` (one line per finding) and ask
   for its `wc -l` back as a read-receipt.
2. Point at `context/seeds.md` for environment facts.
3. Name the specific `context/<ID>.md` files the surface can collide with. Nothing else.

**Never put `carry_context.md` in a prompt.** It is ~84 KB / ~23k tokens against a
131072-token window (measured from the servers' `/slots`), and it grows every dispatch.
Its generated header says so.

Rules paid for in refuted findings:

- **Never name the KIND of finding you expect**, cite a precedent as a template, or
  frame settled context as a discovery. Three reviewers produced findings to match a
  shape a brief described — one invented a "paraphrased quote" that was a verbatim
  substring. Put precedents in a SETTLED block as things *not* to re-file.
- **Say that a clean result stated precisely beats a speculative finding.** Step 7b-i
  did exactly that and was right.
- **Scope to one surface.** Two surfaces, seven files and four repos in one brief is
  too much. A step line in `findings.md` that names three things (7c did) is three
  briefs, not one — split it and record the split.
- **Never ask for a measurement** (see the slots above). A question whose answer is a
  file mode, a group's membership, or whether a service is up belongs to synthesis.
  Ask the reviewer which line decides it; then go and measure it.
- Ask for the claims checked and found CORRECT, not only the defects — you need the
  coverage.

## Adjudicating a RETURN

Re-read every cited line yourself. Then, in this order:

1. **Read one line past any gate** a reviewer reports. Exemptions sit adjacent to
   conditions — `risk_pool.py:513` is the gate and `:514` is the carve-out.
2. **Before filing a design-shaped security finding, grep the specs** for the component
   and read the section that decides the tier or boundary. A spec that names,
   quantifies and accepts a risk turns a finding into a ruled-out ruling; the residue is
   usually a documentation defect nearby.
3. **Census a class before scoping its fix.** W9 said "stop citing dependencies" would
   delete 21 accurate pointers. W11 exists because W9's census was scoped to Python
   files and could not see `workers.yaml`.
4. **Test your own filters against a case they must KEEP.** Five instances now, three in
   one session: a row regex that counted 38 of 39 findings, a `pgrep` that made
   `dispatch.sh` refuse on behalf of its own launcher, and `grep -vE '\.py:'` that
   returned zero because the citation it sought contains `.py:`.
5. A finding whose body says nothing is wrong is not a finding. An inventory correction
   goes in the SETTLED block phrased as not-a-finding.

## Closeout, every dispatch

```
# 1. file in the register (one row: ID | body | citation | severity -- all four)
#    docs/audit/findings.md
# 2. append rulings + reusable facts to the archive, anchored on "\n## Ruled-out rulings"
#    docs/audit/qwen/verified/established_context.md
# 3. write the report
#    docs/audit/qwen/verified/<step>.1.verified.md
python3 docs/audit/qwen/mkcarry.py      # synthesis's flat reference
python3 docs/audit/qwen/mkctx.py        # the per-finding context the NEXT brief uses
.venv/bin/python -m pytest --collect-only -q    # the gate; cite the command, not the count
git -C /mnt/secondary/projects/PARE status --short   # before staging, always
# stage EXPLICIT paths -- never `git add -A`
```

**`context/` is wholly generated — never hand-write into it.** `mkctx.py:85` is
`shutil.rmtree(OUT)` before it regenerates, so any file you create under
`context/` is destroyed on the next run without a word. A reusable method rule is
added by appending a `### REUSABLE — <title>` block to `established_context.md`;
`mkctx.py:72-75` collects those and `:130-132` numbers them in document order, so
appending at EOF gives the next number. Observed: rules 24 and 25 were written
directly as files, and the only evidence was mkctx's own summary line saying
`rules: 23 files` after two had been added — git showed nothing, because nothing
new survived to be untracked. **Read that summary line every time; it is the
receipt.**

Four untracked files at repo root (`mutants-task-3-and-1.yaml`,
`mutations-task-5.yaml`, `test-write.txt`,
`docs/superpowers/plans/2026-10-06-artifact-wiring-p4.md`) are known-inert leftovers
and **must stay untracked**.

For any FULL test run, set `PARE_WORKERS_YAML_PATH` or `PARE_TUI_HARDWARE_ENDPOINT`
first, or the result depends on whether the bench Pi is powered on (Q9).

Secrets: `/home/edible/.config/llama/token.env` holds manager tokens, mode 0600. Never
read them into a transcript, a brief or a register, and tell reviewers not to ask.

## Where things are

| what | where |
|---|---|
| the register (canonical, one row per finding) | `docs/audit/findings.md` |
| the run log | `docs/audit/notes.md` |
| the narrative archive | `docs/audit/qwen/verified/established_context.md` |
| per-finding context for briefs | `docs/audit/qwen/verified/context/` + `INDEX.md` |
| reusable method rules | `docs/audit/qwen/verified/context/rules/` |
| per-file rulings | `docs/audit/qwen/verified/*.verified.md` |
| what is left to do | `docs/audit/findings.md`, "Not yet covered" |

## What is left

Steps 3, 5, 6c, 6d, 7b-ii, 7c, 8, the apk_re_agents X/W check, and the **222-lead
recovery sub-audit** — the stated blocker on closing the audit (10–15 dispatches;
`pare/agent.py` 103 leads and `pare/tui/app.py` 96 must re-open as multi-task files,
and should be done BEFORE touching those files, since `app.py:744` is X6's fix site).
See `findings.md`'s "Not yet covered" for the current state of each.
