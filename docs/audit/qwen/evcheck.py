#!/usr/bin/env python3
"""Sweep an audit inventory output directory for evidence-citation accuracy.

The gate (run_inventory.check_object) validates only the MAIN quote
(`line`/`quote`). The p5 rows also carry `evidence_line`/`evidence_quote`,
which no gate has ever checked. This sweep re-checks every evidence citation
against the file it names, at FULL scope (every data row in the inventory,
not a subset), and reports the two inaccurate classes separately because they
need different handling at synthesis:

  off_by_one  — the quote sits on an adjacent line; the lead is probably
                sound and the cite is shifted (fix the line number)
  nowhere     — the quote is not on the cited line NOR an adjacent line:
                paraphrase / quote-style normalization, or possibly invented
                evidence (the dangerous class — check these by hand)

A row "carries a checkable evidence citation" iff:
  - it parses to a dict, and
  - `evidence_line` is an int, and
  - `evidence_quote` is a str that is non-empty after .strip(), and
  - `file` names a readable file.

Inaccurate iff NOT (1 <= evidence_line <= len(lines) and
evidence_quote.strip() in lines[evidence_line - 1]).

Usage: evcheck.py [out-dir]   (default: <here>/out)
"""
import json
import sys
from pathlib import Path


def main() -> int:
    out_dir = (Path(sys.argv[1]) if len(sys.argv) > 1
               else Path(__file__).resolve().parent / "out")
    data_files = sorted(p for p in out_dir.glob("*.jsonl")
                        if not p.name.endswith(".rejects.jsonl"))
    cited = inaccurate = off_by_one = nowhere = 0
    cache: dict[str, list[str] | None] = {}

    def lines_for(path: str):
        if path not in cache:
            try:
                cache[path] = Path(path).read_text(errors="replace").splitlines()
            except OSError:
                cache[path] = None
        return cache[path]

    for p in data_files:
        for line in p.read_text().splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            eline = obj.get("evidence_line")
            equote = obj.get("evidence_quote")
            fpath = obj.get("file")
            if (not isinstance(eline, int) or isinstance(eline, bool)
                    or not isinstance(equote, str) or not equote.strip()
                    or not isinstance(fpath, str)):
                continue  # does not carry a checkable evidence citation
            lines = lines_for(fpath)
            if lines is None:
                continue  # file not readable -> not checkable
            cited += 1
            q = equote.strip()
            idx = eline - 1
            ok = 0 <= idx < len(lines) and q in lines[idx]
            if ok:
                continue
            inaccurate += 1
            shifted = any(0 <= a < len(lines) and q in lines[a]
                          for a in (idx - 1, idx + 1))
            cls = "off_by_one" if shifted else "nowhere"
            if shifted:
                off_by_one += 1
            else:
                nowhere += 1
            print(f"INACCURATE {p.name} evidence_line={eline} class={cls}")

    rate = f"{inaccurate / cited * 100:.1f}%" if cited else "n/a"
    print(f"dir: {out_dir}")
    print(f"cited={cited} inaccurate={inaccurate} ({rate} of cited rows)")
    print(f"  off_by_one={off_by_one}  nowhere={nowhere}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
