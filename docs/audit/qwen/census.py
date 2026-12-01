#!/usr/bin/env python3
"""Census of an audit inventory output directory.

Wave-1 conventions:
  outputs — data .jsonl files (excluding .rejects.jsonl)
  rows    — all rows across the data files
  leads   — rows that are NOT an exact {"none": true} marker
  none    — rows that ARE exactly {"none": true}
  EMPTY   — data files with zero rows

A 0-row data file is the standing invariant that should have caught the
field-per-line fragmentation hole on day one: no pass may finish with an
empty .jsonl. When EMPTY is non-zero the names are listed and the exit
status is 1, so this can be run as a check:

    .venv/bin/python docs/audit/qwen/census.py [out-dir]   (default: <here>/out)

It also prints the reject-reason breakdown across all .rejects.jsonl files,
so a wave's reject mix (not_json vs quote_mismatch vs not_object) is one
command away from the ledger.
"""
import json
import sys
from collections import Counter
from pathlib import Path


def main() -> int:
    out_dir = (Path(sys.argv[1]) if len(sys.argv) > 1
               else Path(__file__).resolve().parent / "out")
    data_files = sorted(p for p in out_dir.glob("*.jsonl")
                        if not p.name.endswith(".rejects.jsonl"))
    outputs = rows = leads = none = empty = 0
    empty_names = []
    for p in data_files:
        outputs += 1
        n = 0
        for line in p.read_text().splitlines():
            if not line.strip():
                continue
            n += 1
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj == {"none": True}:
                none += 1
            else:
                leads += 1
        rows += n
        if n == 0:
            empty += 1
            empty_names.append(p.name[: -len(".jsonl")])
    reasons: Counter[str] = Counter()
    rejects_files = reject_rows = 0
    for p in sorted(out_dir.glob("*.rejects.jsonl")):
        rejects_files += 1
        for line in p.read_text().splitlines():
            if not line.strip():
                continue
            reject_rows += 1
            try:
                reasons[json.loads(line).get("reason", "<no reason>")] += 1
            except json.JSONDecodeError:
                reasons["<unparseable reject row>"] += 1
    print(f"dir: {out_dir}")
    print(f"outputs={outputs} rows={rows} leads={leads} none={none} EMPTY_outputs={empty}")
    print(f"rejects_files={rejects_files} reject_rows={reject_rows}")
    for reason, count in reasons.most_common():
        print(f"  {reason}: {count}")
    if empty_names:
        print(f"EMPTY outputs (invariant violated): {', '.join(empty_names)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
