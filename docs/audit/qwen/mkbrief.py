"""Generate the boilerplate half of a reviewer-egpu dispatch brief.

Every number in the generated text is MEASURED here, not transcribed: lead
counts per pass, which passes are {"none": true}, the carry_context.md
line count the reviewer must confirm, HEAD, the rejects characterization, and
any reflow-resolved leads. That removes the class of brief defect where a
count was copied from the previous dispatch.

What it does NOT write is the judgment: the SOURCE description, the
file-specific "CRITICAL inventory artifacts" notes, and the per-pass METHOD
bullets. Those are printed as TODO markers for the dispatching session to fill,
because they are where a brief either directs the reviewer at the real
mechanism or wastes the dispatch.

Usage:
  python docs/audit/qwen/mkbrief.py <stem> <source-path> [out-dir] [hand-lead-count]
"""
from __future__ import annotations
import json, pathlib, subprocess, sys

PASSES = ["p1_timeouts_waits", "p2_exceptions_tasks", "p3_state_writes",
          "p4_external_effects", "p5_claims"]
SCHEMAS = {
    "p1_timeouts_waits": '- p1: {"kind" (timeout|sleep|event_wait|queue_wait|lock|gather|executor|subprocess|http_no_timeout), "line", "quote", "value", "on_expiry", "enclosing_function"}',
    "p2_exceptions_tasks": '- p2 A (except/finally clause): {"part":"A","line","quote","catches","try_line","handler_does","enclosing_function"}\n- p2 B (un-try\'d await in loop/background fn): {"part":"B","line","quote","enclosing_function"}\n- p2 C (task/executor creation): {"part":"C","line","quote","result_kept","result_awaited_or_checked","enclosing_function"}',
    "p3_state_writes": '- p3 (state write): {"target","new_value","locks_held","awaits_between_read_and_write","line","quote","enclosing_function"}',
    "p4_external_effects": '- p4 (external effect): {"kind" (file_read|file_write|fs_query|subprocess|http|db|env_read|system_info), "target","atomic_or_partial","failure_handled_here","line","quote",...}',
    "p5_claims": '- p5 (doc-vs-code claim): {"claim","quote","line","about","verdict" (consistent|contradicted|cannot_tell_from_this_file),"evidence_line","evidence_quote"}',
}
REPO = "/mnt/secondary/projects/PARE"

def main(stem: str, srcpath: str, out_dir: str = "docs/audit/qwen/out",
         hand: int = 0) -> None:
    """`hand` = leads the dispatching session will HAND-TRANSCRIBE into the
    brief (e.g. to cover a measured pass gap). They do not exist in any pass
    file, so only the caller knows the number; passing it keeps the generated
    RETURN spec from contradicting the brief it is generating."""
    hand = int(hand)
    out = pathlib.Path(out_dir)
    src = pathlib.Path(srcpath).read_text().splitlines()
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    ctx = pathlib.Path("docs/audit/qwen/verified/carry_context.md")
    ctx_lines = len(ctx.read_text().splitlines())

    present, none_passes, total = [], [], 0
    for pas in PASSES:
        f = out / f"{pas}__{stem}.jsonl"
        if not f.exists():
            continue
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        leads = [r for r in rows if r.get("none") is not True]
        if leads:
            present.append((pas, leads, f))
            total += len(leads)
        else:
            none_passes.append((pas, f.stat().st_size))

    print(f"""You are verifying audit-inventory leads for the PARE codebase. READ-ONLY on the
repo: do not edit/create/delete any repo file EXCEPT the single report file named
in OUTPUT (if the write tool is denied, return the full report content in your
final message instead). Repo: {REPO} at HEAD {head} (main).

INPUT LEADS (jsonl, one JSON object per line):""")
    for i, (pas, leads, f) in enumerate(present, 1):
        print(f"{i}. {REPO}/{f.as_posix()} ({len(leads)} lead{'s' if len(leads) != 1 else ''})")
    if none_passes:
        ns = [p for p, _ in none_passes]
        names = ns[0] if len(ns) == 1 else " and ".join([", ".join(ns[:-1]), ns[-1]])
        sizes = "/".join(str(s) for _, s in none_passes)
        print(f'\n{names} for this file are {{"none": true}} ({sizes} bytes) — zero'
              f'\nleads, verified before dispatch.')

    # reflow-resolved extras
    sys.path.insert(0, "docs/audit/qwen")
    import reflow  # noqa: E402
    recs = []
    for pas, _, _ in present + [(p, None, None) for p, _ in none_passes]:
        rf = out / f"{pas}__{stem}.rejects.jsonl"
        if not rf.exists() or not rf.stat().st_size:
            continue
        kf = out / f"{pas}__{stem}.jsonl"
        kept = set()
        if kf.exists():
            for l in kf.read_text().splitlines():
                if l.strip():
                    r = json.loads(l); kept.add((r.get("line"), r.get("quote")))
        objs, other = reflow.reassemble(rf)
        seen = set()
        for o in objs:
            k = (o.get("line"), o.get("quote"))
            if not isinstance(o, dict) or k in kept or k in seen:
                continue
            seen.add(k)
            span = reflow.locate(o.get("quote") or "", src)
            recs.append((pas, span, o, other))
        # quote_mismatch rejects ARE the wrapped-quote class reflow exists
        # for. Unlike not_json fragments they need no reassembly: each row is
        # already a complete lead object (line, quote, claim, verdict, about)
        # that failed ONLY the citation gate's single-line substring match.
        # reflow.reassemble() returns them in `other`, so recovering `objs`
        # alone dropped every one of them from every brief ever generated --
        # 222 deduped, locatable, never-adjudicated leads across 11 source
        # files, measured 2026-11-25. They need locating, nothing more.
        for o in other:
            if not isinstance(o, dict) or o.get("reason") != "quote_mismatch":
                continue
            k = (o.get("line"), o.get("quote"))
            if k in kept or k in seen:
                continue
            seen.add(k)
            span = reflow.locate(o.get("quote") or "", src)
            recs.append((pas, span, o, other))
    if recs:
        print(f"\nEXTRA LEAD(S) RECOVERED FROM THE REJECTS FILE (not in the jsonl above). The")
        print("citation gate validates a quote by single-line substring match, so a lead whose")
        print("quote is a docstring/comment SENTENCE the source wraps across lines is rejected")
        print("even though the claim is real. Resolved before dispatch to the minimal source")
        print("span that actually carries the quote (docs/audit/qwen/reflow.py), each")
        print("resolution re-verified:\n")
        for pas, span, o, _ in recs:
            tag = f"{pas[:2]}-rec:{span[0]}-{span[1]}" if span else f"{pas[:2]}-rec:UNRESOLVED(cited {o.get('line')})"
            print(f"  {tag}  verdict={o.get('verdict')}")
            print(f"    claim: {json.dumps(reflow.norm(str(o.get('claim') or o.get('quote'))))}")
        print(f"\nAdjudicate all of them. This dispatch therefore covers {total + len(recs) + hand} leads, not {total}.")

    print(f"\nLead schemas (only the passes present in this task; all leads carry \"file\" = {srcpath}):")
    for pas, leads, _ in present:
        if pas == "p2_exceptions_tasks":
            # Only the parts this file actually carries: a schema for a part
            # with no leads invites the reviewer to look for leads that do not
            # exist (and p2 part-B mislabels are already a known artifact).
            parts = sorted({r.get("part") for r in leads if r.get("part")})
            for block in SCHEMAS[pas].split("\n"):
                if any(f"p2 {x} " in block for x in parts) or not parts:
                    print(block)
        else:
            print(SCHEMAS[pas])

    print(f"\nSOURCE: {REPO}/{srcpath} ({len(src)} lines). TODO_SOURCE_DESCRIPTION")

    print(f"""
ESTABLISHED CONTEXT — CARRY BY REFERENCE: read
{REPO}/docs/audit/qwen/verified/carry_context.md IN
FULL before adjudicating anything, and confirm its length is {ctx_lines} lines (report
the number you measured in your RETURN). Build on it; do not re-litigate
anything it settles and do not re-file a finding it already records.
TODO_RELEVANT_CONTEXT

CRITICAL inventory artifacts (expect them here):
TODO_FILE_SPECIFIC_ARTIFACTS
- p5's within-file boundary produces false "cannot_tell" and false
  "contradicted" for cross-file claims: a claim can be true because a helper
  elsewhere (including agent_core in
  {REPO}/.venv/lib/python3.12/site-packages/agent_core/)
  makes it true. Follow the chain before confirming any contradiction.

METHOD — for each lead:
1. Locate the cited line: grep -n a distinctive fragment of the quote, then read
   ONLY the cited line plus ~15 lines around it. Do not read whole files (same
   for agent_core files). Build context with several ranged reads/greps.
2. Judge the SUBSTANCE:
TODO_PER_PASS_METHOD
   - Do NOT invent issues the lead does not point at. No style findings.
3. Classify each confirmed issue: A (async/concurrency), O (ordering/
   interleaving), Q (QoL/stability — not a bug), D (config/docs drift),
   S (startup/deploy/host), W (docs vs code), X (security). Severity:
   High / Medium / Low / Cosmetic.
4. If NOT a real issue, rule it out with a 5-15 word reason grounded in what the
   code actually does.

OUTPUT — write exactly one report file:
{REPO}/docs/audit/qwen/verified/{stem}.1.verified.md
Format:
- Line 1: `# Verified: {stem} {'+'.join(f'{p[:2]}({len(l)})' for p, l, _ in present)}{f'+rec({len(recs)})' if recs else ''} (task 1/1)`
- One `## F<n> [cat][sev] <one-line title>` block per CONFIRMED finding (dedup:
  same line in multiple passes = one finding). 2-6 sentences of evidence with
  exact file:line refs and a short code quote, plus a `Leads:` line.
- `## Ruled out` — one line per lead or coherent group:
  `p5:<line> — <5-15 word reason>` (group when the reason is shared).
- `## Notes` — mislabeled leads, anything unverifiable, the p5 verdict counts you
  observed in this file.

RETURN (final message, under ~70 lines — the synthesis session works from this
alone; if the report could not be written, include the FULL report here):
- `Report written: yes|no`
- `carry_context.md lines measured: <n>`
- `Confirmed:` one line per finding: `[cat][sev] <title> — <file:line>`
- `Ruled out: <N> leads (report has reasons)` — N must account for all {total + len(recs) + hand}{f' ({total} kept + {len(recs)} recovered + {hand} hand-transcribed)' if (recs or hand) else ''}
- `p5 verdicts seen: consistent=<n> contradicted=<n> cannot_tell=<n>`{' (the kept leads only; report the recovered one(s) separately)' if recs else ''}
- `Quote/schema mismatches: <list or none>`
- `Unverifiable: <list or none>`""")

if __name__ == "__main__":
    main(*sys.argv[1:5])
