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

def _src_map() -> dict:
    """rejects-filename -> source path, so quote_mismatch rows can be located.

    Built by matching a pass file's stem against the real tree, the same way
    the inventory derived the stem in the first place.
    """
    PASSES = ("p1_timeouts_waits", "p2_exceptions_tasks", "p3_state_writes",
              "p4_external_effects", "p5_claims")
    srcs = {}
    for pkg in ("pare", "bench", "scripts"):
        for p in pathlib.Path(pkg).rglob("*.py"):
            srcs[str(p).replace("/", "_").replace(".py", "")] = str(p)
    m = {}
    for rj in out.glob("*.rejects.jsonl"):
        base = rj.name.replace(".rejects.jsonl", "")
        for pas in PASSES:
            if base.startswith(pas + "__"):
                hit = srcs.get(base[len(pas) + 2:])
                if hit: m[rj.name] = hit
                break
    return m

SRC = _src_map()
tot_extra = tot_unparse = files = tot_qm = tot_qm_loc = 0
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
    # quote_mismatch rows are the wrapped-quote class: already-complete lead
    # objects that failed ONLY the single-line citation match. They need no
    # reassembly, just locating -- so they are deduped against kept here and
    # resolved with reflow.locate, exactly as mkbrief now recovers them.
    #
    # BUG FIXED 2026-11-25: the row was gated on `extras or unparse`, so a
    # pass file whose rejects are PURELY quote_mismatch was never printed at
    # all, and the quote_mismatch column was unreachable dead code that could
    # only ever report 0. The two largest holders of the class --
    # p5_claims__pare_agent (103) and p5_claims__pare_tui_app (96) -- were
    # invisible, and findings.md cited this script as the authority for the
    # claim that the class is "concentrated in files CLOSED BEFORE dispatch
    # 38". It was measured with a ruler that could not see it.
    qm_rows = [x for x in other if x.get("reason") == "quote_mismatch"]
    qm_new = qm_loc = 0
    if qm_rows:
        srcp = SRC.get(rj.name)
        src = pathlib.Path(srcp).read_text().splitlines() if srcp else None
        qseen = set()
        for x in qm_rows:
            k = (x.get("line"), x.get("quote"))
            if k in kept or k in qseen: continue
            qseen.add(k); qm_new += 1
            if src is not None and rf.locate(x.get("quote") or "", src):
                qm_loc += 1
    if extras or unparse or qm_rows:
        files += 1; tot_extra += extras; tot_unparse += len(unparse)
        tot_qm += len(qm_rows); tot_qm_loc += qm_loc
        rows_out.append((rj.name.replace(".rejects.jsonl",""),
                         f"extras={extras} unparseable={len(unparse)} "
                         f"quote_mismatch={len(qm_rows)} (new={qm_new} "
                         f"locatable={qm_loc}) kept={len(kept)}"))
for n, s in rows_out: print(f"{n:52} {s}")
print(f"\nfiles with recoverable extras, unparseable fragments or quote_mismatch "
      f"rows: {files}; total extras {tot_extra}; unparseable {tot_unparse}; "
      f"quote_mismatch {tot_qm} (locatable+deduped {tot_qm_loc})")
