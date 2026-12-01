"""Resolve reflowed-quote rejects into citable leads.

The inventory's citation gate (run_inventory.check_object) validates a lead by
single-line substring match. A model that quotes a whole docstring SENTENCE the
source wraps across several lines therefore fails the gate, and the lead lands
in <pass>.rejects.jsonl -- even though the claim itself is about real code.

This finds, for each such reject, the minimal span of source lines whose
whitespace-normalized join contains the quote, so the lead can be dispatched
with a citation a human (and a reviewer subagent) can check: p5-rec:<start>-<end>.

Counts are not recorded here -- run it and read the output.
"""
from __future__ import annotations
import json, pathlib, re, sys

def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("—", "--").replace("’", "'")).strip()

def prose(line: str) -> str:
    """One source line as the prose it carries, with the seams a reflowed quote
    crosses removed: a leading comment marker, and the string-literal quote
    characters at either END of an implicitly-concatenated fragment.

    A docstring sentence the source wraps becomes several lines. When those
    lines are adjacent string literals ("...a " "b...") or comment
    continuations (# a / # b), joining the raw lines leaves a seam ('" "' or
    '#') inside the text and the quote can never be found. Stripping only at
    the ends of each line leaves the prose itself intact.
    """
    s = line.strip()
    s = re.sub(r'^#+\s*', '', s)
    s = re.sub(r'^[rbfuRBFU]{0,2}("""|\'\'\'|"|\')', '', s)
    s = re.sub(r'("""|\'\'\'|"|\')\s*,?\s*$', '', s)
    return norm(s)

def reassemble(rejects: pathlib.Path) -> tuple[list[dict], list[dict]]:
    """Return (objects reassembled from not_json fragments, other reject rows).

    The fragments are field-per-line pieces of pretty-printed JSON, in stream
    order, so concatenating and parsing recovers the objects. Two things make a
    single accumulate-and-try loop insufficient, both observed in the real
    output:

    - several objects can arrive with no separator, so one buffer holds more
      than one object (raw_decode is used to take them one at a time); and
    - one malformed object POISONS everything after it if the buffer is never
      reset: a model that emitted a docstring's closing triple quote inside a
      quoted value, unescaped, produced a buffer that could never parse, and
      the two valid objects that followed it were silently swallowed into the
      tail (p5_claims__pare_tui_widgets_statusbar, line 92).

    So on a hard parse failure this resyncs to the next plausible object start
    and keeps going, and reports whatever still cannot be parsed. Anything
    reported is a real reject to look at by hand, not an artifact of the
    reader.
    """
    rows = [json.loads(l) for l in rejects.read_text().splitlines() if l.strip()]
    frags = [r["raw"] for r in rows if r.get("reason") == "not_json"]
    other = [r for r in rows if r.get("reason") != "not_json"]
    dec = json.JSONDecoder()
    buf, objs = "", []
    def drain(buf: str) -> str:
        """Take every complete object off the front of buf; return the rest."""
        while True:
            s = buf.lstrip()
            if not s:
                return ""
            try:
                obj, idx = dec.raw_decode(s)
            except ValueError:
                return s
            objs.append(obj)
            buf = s[idx:]
    for frag in frags:
        buf = drain(buf + frag)
    if buf.strip():
        # Resync: a poisoned prefix must not consume the objects behind it.
        rest = buf
        while True:
            m = re.search(r'\}?\s*\{\s*"', rest[1:])
            if not m:
                break
            cut = 1 + m.start() + (m.group().index("{"))
            bad, rest = rest[:cut], rest[cut:]
            if bad.strip():
                other.append({"reason": "unparseable_fragment", "raw": bad.strip()})
            rest = drain(rest)
            if not rest.strip():
                rest = ""
                break
        if rest.strip():
            other.append({"reason": "unparseable_fragment", "raw": rest.strip()})
    return objs, other


def locate(quote: str, src: list[str], max_span: int = 8) -> tuple[int, int] | None:
    """Minimal 1-indexed [start, end] whose normalized join contains the quote."""
    # The quote carries the SAME seams as the source, and carries them
    # internally: a model quoting a two-line comment keeps the second line's
    # "#", and one quoting concatenated literals keeps the '" "'. So treat the
    # quote as lines and prose() each, exactly as the source side is treated.
    q = norm(" ".join(prose(l) for l in quote.splitlines()))
    if not q:
        return None
    nsrc = [prose(l) for l in src]
    for span in range(1, max_span + 1):
        for i in range(len(src) - span + 1):
            if q in norm(" ".join(nsrc[i:i + span])):
                return i + 1, i + span
    return None

def main(out_dir: str, stem: str, pas: str, srcpath: str) -> None:
    out = pathlib.Path(out_dir)
    src = pathlib.Path(srcpath).read_text().splitlines()
    kept_f = out / f"{pas}__{stem}.jsonl"
    kept = set()
    if kept_f.exists():
        for l in kept_f.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                kept.add((r.get("line"), r.get("quote")))
    objs, other = reassemble(out / f"{pas}__{stem}.rejects.jsonl")
    extras, seen = [], set()
    for o in objs:
        if not isinstance(o, dict):
            continue
        key = (o.get("line"), o.get("quote"))
        if key in kept or key in seen:
            continue
        seen.add(key); extras.append(o)
    print(f"# {srcpath}  pass={pas}  kept={len(kept)}  reassembled={len(objs)}  "
          f"extras_deduped={len(extras)}  other_rejects={len(other)}")
    unresolved = 0
    for o in extras:
        span = locate(o.get("quote") or "", src)
        cited = o.get("line")
        if span is None:
            unresolved += 1
            print(f"  UNRESOLVED cited={cited} quote={norm(str(o.get('quote')))[:90]!r}")
            continue
        s, e = span
        tag = "" if s == cited else f"  (cited :{cited})"
        print(f"  {pas[:2]}-rec:{s}-{e}{tag}  verdict={o.get('verdict')}  "
              f"claim={norm(str(o.get('claim')))[:100]!r}")
    for r in other:
        print(f"  OTHER[{r.get('reason')}] line={r.get('line')} "
              f"quote={norm(str(r.get('quote') or r.get('raw')))[:80]!r}")
    print(f"  resolved={len(extras)-unresolved} unresolved={unresolved}")

if __name__ == "__main__":
    main(*sys.argv[1:5])
