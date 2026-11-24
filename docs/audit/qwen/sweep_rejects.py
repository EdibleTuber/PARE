"""Sweep every rejects file in an inventory out/ dir for recoverable leads.

Prints one line per pass file whose rejects hold objects that are NOT in its
kept jsonl ("extras"), or fragments that cannot be parsed at all. Counts are
printed, never recorded here: re-run it rather than citing a number that rots.

An "extra" is a real claim about real code whose CITATION the single-line
quote gate could not validate -- usually a docstring sentence the source wraps
across lines. docs/audit/qwen/reflow.py resolves most of them to the source
span that carries them. They are not lost leads in the sense of a tooling bug
losing data; they are leads the gate declined, which the step-8 manual
p5-rejects review owns.

Usage:
  python docs/audit/qwen/sweep_rejects.py
"""
import importlib.util, pathlib, json, collections
spec = importlib.util.spec_from_file_location("rf","docs/audit/qwen/reflow.py")
rf = importlib.util.module_from_spec(spec); spec.loader.exec_module(rf)
out = pathlib.Path("docs/audit/qwen/out")
tot_extra = tot_unparse = files = 0
rows_out = []
for rj in sorted(out.glob("*.rejects.jsonl")):
    if not rj.stat().st_size: continue
    kf = out / rj.name.replace(".rejects.jsonl", ".jsonl")
    kept = set()
    if kf.exists():
        for l in kf.read_text().splitlines():
            if l.strip():
                r = json.loads(l); kept.add((r.get("line"), r.get("quote")))
    try:
        objs, other = rf.reassemble(rj)
    except Exception as e:
        rows_out.append((rj.name, f"READER ERROR {e}")); continue
    seen, extras = set(), 0
    for o in objs:
        if not isinstance(o, dict): continue
        k = (o.get("line"), o.get("quote"))
        if k in kept or k in seen: continue
        seen.add(k); extras += 1
    unparse = [x for x in other if x.get("reason") == "unparseable_fragment"]
    qm = [x for x in other if x.get("reason") == "quote_mismatch"]
    if extras or unparse:
        files += 1; tot_extra += extras; tot_unparse += len(unparse)
        rows_out.append((rj.name.replace(".rejects.jsonl",""), f"extras={extras} unparseable={len(unparse)} quote_mismatch={len(qm)} kept={len(kept)}"))
for n, s in rows_out: print(f"{n:52} {s}")
print(f"\nfiles with recoverable extras or unparseable fragments: {files}; total extras {tot_extra}; unparseable {tot_unparse}")
