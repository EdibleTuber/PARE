#!/usr/bin/env python3
"""Generic p6-subset fragment recovery with a proper source map.

Usage: recover_p6.py <pass-name> <file...>

recover_fragments.py only maps per-file pass names (code_files()); for p6
passes it builds an empty source map and every re-gated object fails
quote_mismatch. This wrapper rebuilds the source map for the named files
and, unlike recover_fragments.py, also appends "summary" rows (the live
gate keeps keep+summary; PAL's script only appends keep, which would drop
p6's per-key rollups).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/mnt/secondary/projects/PARE/docs/audit/qwen")
from run_inventory import check_object, numbered
from recover_fragments import parse_objects

name = sys.argv[1]
files = [Path(x) for x in sys.argv[2:]]
sources = {str(f): numbered(f) for f in files}

out_dir = Path("/mnt/secondary/projects/PARE/docs/audit/qwen/out")
rj = out_dir / f"{name}.rejects.jsonl"
frags = [json.loads(l)["raw"] for l in open(rj)
         if json.loads(l).get("reason") == "not_json"]
objs = parse_objects("\n".join(frags))
kept, summaries, failed = [], [], 0
for obj in objs:
    kind, obj = check_object(obj, sources, None)
    if kind == "keep":
        kept.append(obj)
    elif kind == "summary":
        summaries.append(obj)
    else:
        failed += 1

dst = out_dir / f"{name}.jsonl"
existing = set()
if dst.is_file():
    existing = {l for l in dst.read_text().splitlines() if l.strip()}
new = [o for o in kept + summaries if json.dumps(o) not in existing]
with dst.open("a") as f:
    for o in new:
        f.write(json.dumps(o) + "\n")
print(f"{name}: {len(frags)} fragments -> {len(objs)} objects: "
      f"{len(kept)} keep, {len(summaries)} summary, "
      f"{failed} failed gate, {len(new)} appended (dedup)")
