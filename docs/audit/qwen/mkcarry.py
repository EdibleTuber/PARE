"""Derive the BOUNDED carry context the reviewer reads, from the full archive.

Run after every dispatch closeout, once established_context.md has its new
block. Carries no lead counts by design: those rot, and findings.md is the
tally's home.

Usage: .venv/bin/python docs/audit/qwen/mkcarry.py
"""
import re, pathlib, collections
src = pathlib.Path("docs/audit/qwen/verified/established_context.md")
lines = src.read_text().splitlines()

# Section boundaries, located not assumed.
def find(pat):
    hits = [i for i, l in enumerate(lines) if l.startswith(pat)]
    assert len(hits) == 1, (pat, hits)
    return hits[0]
i_seeds, i_find, i_ruled = find("## Seeds"), find("## Confirmed findings"), find("## Ruled-out rulings")

seeds = "\n".join(lines[i_seeds:i_find]).rstrip()
findings = "\n".join(lines[i_find:i_ruled]).rstrip()

# Block headers in the ruled-out section: "path (dispatch N, ..."
hdr = re.compile(r"^([a-z][\w/\.]+\.py) \(dispatch (\d+)")
blocks = []  # (start, path, dispatch)
for i in range(i_ruled, len(lines)):
    m = hdr.match(lines[i])
    if m:
        blocks.append((i, m.group(1), int(m.group(2))))
assert blocks, 'no dispatch blocks found — has the archive format changed?'

# Index: one line per FILE, listing its dispatches and its report glob.
by_file = collections.OrderedDict()
for _, path, d in blocks:
    by_file.setdefault(path, []).append(d)
def rng(ds):
    return f"dispatch {ds[0]}" if len(ds) == 1 else f"dispatches {ds[0]}-{ds[-1]}"
stem = lambda p: p.replace("/", "_").replace(".py", "")
index = "\n".join(
    f"- `{p}` — {rng(sorted(set(ds)))}, CLOSED; rulings in "
    f"docs/audit/qwen/verified/{stem(p)}.*.verified.md"
    for p, ds in by_file.items())

# REUSABLE FACTS subsections, verbatim, with the file they came from.
reuse = []
starts = [b[0] for b in blocks] + [len(lines)]
for n, (s, path, d) in enumerate(blocks):
    body = lines[s:starts[n+1]]
    for j, l in enumerate(body):
        if "REUSABLE FACTS" in l:
            chunk = body[j:]
            # trim trailing blanks
            while chunk and not chunk[-1].strip(): chunk.pop()
            reuse.append(f"### From `{path}` (dispatch {d})\n\n" + "\n".join(chunk))
            break
# No count assertion: both numbers grow every dispatch. They are REPORTED below
# instead, so a drop is visible without a literal that rots.

out = f"""# Carry context — PARE audit synthesis (BOUNDED; read this one in full)

Derived 2026-11-24 from docs/audit/qwen/verified/established_context.md, which
remains the full archive and is NOT deleted. WHY THIS FILE EXISTS: the archive
grows ~60 lines per dispatch and every dispatch re-read all of it, so by
dispatch 40 it was 3817 lines (~200 KB) of preamble to adjudicate files of
~100 lines. Total reading was quadratic in dispatch count. This file is flat:
seeds + confirmed findings + reusable cross-file facts + an index of closed
files. Per-dispatch narrative and per-lead rulings are NOT here; they live in
docs/audit/notes.md and in each file's own verified/*.verified.md, and the
index below says which report to open.

HOW TO USE IT. Read this file in full and confirm its `wc -l` in your RETURN,
as before. If a lead's adjudication turns on a ruling already made for another
file, open that file's report from the index rather than guessing — and say in
the RETURN that you did. Do NOT re-file a lead against a file the index marks
CLOSED. The dispatch brief's own RELEVANT CONTEXT section carries the
cross-file facts that this dispatch is expected to need; this file is the
backstop, not the primary channel.

{seeds}

{findings}

## Reusable cross-file facts (verbatim from the archive)

These are the facts later dispatches have actually needed. Blocks from
dispatches 1-36 did not separate their reusable facts from their narrative, so
for those the index below points at the report.

{chr(10).join(reuse)}

## Closed files (index — rulings live in the named reports)

{index}

For the current tally and the per-file prose, read docs/audit/findings.md;
for the run log, docs/audit/notes.md. Do not cite a lead count from this
file — it deliberately carries none.
"""
dst = pathlib.Path("docs/audit/qwen/verified/carry_context.md")
dst.write_text(out)
print(f"wrote {dst}: {len(out.splitlines())} lines "
      f"(archive {len(lines)} lines — run wc -l for the authority)")
print(f"files indexed: {len(by_file)}, blocks: {len(blocks)}, reusable-facts sections: {len(reuse)}")
