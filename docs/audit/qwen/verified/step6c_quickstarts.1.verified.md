# Verified: step 6c — the three operator quickstarts

- Repo: PARE, `main`, HEAD `75c8e78`. Installed agent_core 1.13.0.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 360-line RETURN,
  exit 0, **1140 seconds** — the longest dispatch of the audit.
- Read-receipt: `INDEX.md` `wc -l = 132` — **correct**.
- Reviewer outcome: **102 claims checked** (frida 32, mitm 48, tui 22), five findings
  filed for triage, all 13 slash commands verified against `pare/commands/`.
- Synthesis outcome: **ZERO new findings. The three quickstarts are CLEAN apart from
  W15's path.** One finding is new sites of W15, one closes an open follow-up, three
  are refuted. The step's real products are a closed census boundary, five measured
  sites on a filed finding, and a calibration result on my own brief.

## The clean result, and why it is worth the dispatch

810 lines of operator documentation, two of the three files with **no prior audit
coverage at all**, and the verifiable claims hold. That is not what the W class has
looked like elsewhere in this audit — W8, W9, W11, W13 and W18 are all live documents
asserting things that are false. These three are not, and `docs/mitm-quickstart.md`
has now supplied the correct wording for two separate findings (W13's tool count,
W18's prefix convention).

## F1 — new sites of W15, and the reviewer got the handling right

`docs/mitm-quickstart.md` sends the operator to `~/Projects/` at six sites. **MEASURED
rather than inherited:** `ls -d /home/edible/Projects` → `No such file or directory`.
Five are actionable instructions — `:57`, `:76`, `:98`, `:113`, `:207` — and `:113`
and `:207` are the sharp ones, because they point at **PARE's own venv under the wrong
root**, so an operator standing in a working copy of PARE gets `No such file or
directory` for a binary they have.

`:313` is excluded, and the distinction is the point: it *quotes the error message* the
operator sees, so as a quotation it is correct. A fix that rewrites all six breaks the
one that was right. Appended to W15's row as new sites, not filed as new — which is
exactly what the brief asked for and exactly what the reviewer did.

The real tree is `/mnt/secondary/projects/`, measured, and W13 had already read
`pare-mitm-mcp`'s contract from there.

## F2 — this closes the follow-up step 3b left open

W18 ended with an explicit boundary: "**NOT resolved here and not claimed either
way:** `search_vault`, `search_capture`, `read_capture`." The reviewer found
`frida-quickstart.md:48` naming two of them and correctly declined to file, citing
W18's gap.

Resolved here, in the reassuring direction. All three are **framework builtins**, not
worker tools:

- `search_capture` — `agent_core/capture/tools.py:10`, `class SearchCapture(Tool)`
- `read_capture` — `agent_core/capture/tools.py:44`
- `search_vault` — `agent_core/tools/_framework.py:87`

They subclass `agent_core.tools.base.Tool` directly, so they never pass through
`tool_factory.py:52`'s `f"{worker.name}_{tool_name}"`. Unprefixed is the correct
spelling, in `system.md` and in the quickstart both. **W18's census is now complete and
its eleven frida sites are the whole of the defect** — which is a stronger finding than
one with an open edge.

## F3 — refuted by its own body, then inverted into a resource

The reviewer wrote: "This is a clarity gap, not a false claim." The brief excluded
style explicitly, so it falls on its own terms.

But reading it produced something better. Checking whether the quickstarts share
W18's defect found the opposite: **both state the convention correctly.**
`docs/frida-quickstart.md:25-26` — "PARE registers its tools as `frida_<tool>`" — and
`docs/mitm-quickstart.md:38-39` — "Tools surface to the model prefixed:
`mitm_list_flows`, `mitm_inject_request`, and so on."

So the convention is written down in the documents the **operator** reads, and nowhere
in the prompt the **model** reads. That sharpens W18 rather than softening it, and it
makes the fix a transcription — the same shape as W13, whose correct wording also
already existed seventeen hours after the defect was committed.

## F4 and F5 — refuted, and together they are a result about my brief

**F5** deferred `PARE_AUDIT_DIR`'s default as a machine measurement. It is
`pare/config.py:39-41`, `Path.home() / ".local" / "share" / "pare" / "audit"`, plain
source in the repo it was reading. The quickstart's claim MATCHES.

**F4** deferred two operator-visible strings because `/mitm`'s behaviour lives in
`pare-mitm-mcp`, "external code." That repo is on this disk at
`/mnt/secondary/projects/pare-mitm-mcp`, and both strings are there:
`src/pare_mitm_mcp/daemon/launcher.py:184` ("mitm daemon did not come up within 5s")
and `:202` ("pkill -f"). **Both claims are TRUE.** Two more MATCHES rows.

**This is my brief overshooting, and it is worth more than the two refutations.** The
6c brief opened with three kinds of fact the reviewer could not settle, written
specifically because 3c and 3d had each asserted a magnitude it had no way to obtain.
It worked — nothing was fabricated this time. And then it produced the mirror failure:
three of the four deferrals across 3c/3d/6c were readable, so the instruction as
written was pushing work onto the one party that cannot parallelise, since reviewers
have no shell and every deferral lands on synthesis.

Rule 33 now carries the two-sided version: hand over what is genuinely out of reach,
and say that source you can open — including a sibling repository — is not that.

## Confirmed by reading, beyond the findings

- **All 13 slash commands exist.** The reviewer verified each against
  `pare/commands/`; spot-checked and correct.
- **The tui quickstart is clean across 22 claims**, including the hardware-endpoint
  fallback at `pare/tui/app.py:120-138` — the same lines Q9 is filed on. The document
  describes production behaviour correctly; Q9 is about the test suite having no
  isolation seam from it, which is a different claim about the same code.
- **`docs/mitm-quickstart.md:18-19`** remains the correctly-worded sibling W13 named,
  and was not re-filed.

## Note on the dispatch

1140 seconds for 102 claims across three files, with per-file counts, a methodology
line each, and the slash-command set verified rather than assumed. The censuses have
held for four dispatches running.

Its judgement on which findings to withhold was also good: it declined to file F1 and
F2 as new findings, citing W15 and W18 by number, and said so in the body. That is the
brief's "new sites of a filed finding are useful; new findings they are not" working
as intended — the first dispatch to apply it unprompted.

## Not claimed

Whether an operator has `~/Projects` as a personal convention on some other host —
W15 is filed on the audited host, where it is measured absent. Whether
`pare-mitm-mcp`'s HEAD on this disk matches what is installed into PARE's venv; W13
measured the contract at `93411ec` and that pin was not re-checked here.
