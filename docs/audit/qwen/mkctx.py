"""Split the audit context into ONE FILE PER FINDING, plus a compact index.

WHY THIS EXISTS. The reviewers run on a local 131072-token context window.
carry_context.md asked each one to read the WHOLE accumulated context in full,
and that file grew every dispatch (1048 -> 1343 lines over ten dispatches).
Step 7b died of it: its prompt reached 79059 tokens -- 60% of the window spent
before the reviewer had written a word -- the server logged
`is_processing: false` with `n_prompt_tokens_processed: 0`, the client dropped
its socket, and the dispatch hung at zero bytes for an hour. Step 46 hung the
same way for 6h32m.

So a brief must no longer hand over the accumulated context. It names the
handful of findings its surface can collide with, and the reviewer opens only
those files. INDEX.md is the only file read in full, and it is one line per
finding by construction.

Derived from docs/audit/findings.md (the canonical per-finding register) and
docs/audit/qwen/verified/established_context.md (the narrative archive).
Neither is modified. Re-run after every dispatch closeout, after mkcarry.py.

Usage: python3 docs/audit/qwen/mkctx.py
"""
import re, pathlib, collections, shutil, textwrap

ROOT = pathlib.Path("docs/audit")
OUT = ROOT / "qwen/verified/context"
CLASS_NAME = {
    "A": "async and concurrency", "O": "ordering", "Q": "QoL and stability",
    "D": "config and docs drift", "S": "startup, deploy and host",
    "W": "docs vs code", "X": "security", "I": "observed live",
}

# ---- 1. the register: one row per finding -------------------------------
reg = (ROOT / "findings.md").read_text().splitlines()
ROW = re.compile(r"^\| ([AOQDSWXI])(\d+) \| (.*) \|\s*$")
findings = []
for n, line in enumerate(reg, 1):
    m = ROW.match(line)
    if not m:
        continue
    cls, num, rest = m.group(1), int(m.group(2)), m.group(3)
    # Bodies contain `|` inside code spans (regex alternations), so split from
    # the RIGHT: severity is last, citation second-to-last, body is the rest.
    parts = rest.rsplit("|", 2)
    assert len(parts) == 3, f"{cls}{num} at findings.md:{n} has no citation column"
    body, cite, sev = (p.strip() for p in parts)
    findings.append(dict(id=f"{cls}{num}", cls=cls, num=num, body=body,
                         cite=cite, sev=sev.replace("*", ""), line=n))
assert findings, "no finding rows parsed — has findings.md's table format changed?"
ids = [f["id"] for f in findings]
dup = [k for k, v in collections.Counter(ids).items() if v > 1]
assert not dup, f"duplicate finding ids: {dup}"

# ---- 2. the archive: ### blocks, matched to the ids they name -----------
arc = (ROOT / "qwen/verified/established_context.md").read_text().splitlines()
heads = [i for i, l in enumerate(arc) if l.startswith("### ")]
# A block ends at the next ### OR at the next LEVEL-2 heading, whichever comes
# first. Without the level-2 stop, a ### that is the last one before a new ##
# section swallows everything up to the next ### thousands of lines later --
# observed: X6.md came out at 4099 lines.
stops = sorted(set(heads) | {i for i, l in enumerate(arc)
                             if l.startswith("## ") and not l.startswith("### ")})
blocks = []
for k, i in enumerate(heads):
    later = [s for s in stops if s > i]
    end = later[0] if later else len(arc)
    while end > i and not arc[end - 1].strip():
        end -= 1
    blocks.append((arc[i][4:].strip(), arc[i:end]))

narrative = collections.defaultdict(list)   # id -> [block text]
rules = []                                  # (title, text)
for title, body in blocks:
    if title.startswith("REUSABLE"):
        rules.append((title, body))
        continue
    named = set(re.findall(r"\b([AOQDSWXI]\d+)\b", title))
    for fid in named & set(ids):
        narrative[fid].append("\n".join(body))

# ---- 3. existing verified reports, so each file can point at one --------
reports = sorted(p.name for p in (ROOT / "qwen/verified").glob("*.verified.md"))

# ---- 4. write one file per finding -------------------------------------
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "rules").mkdir(parents=True)

def wrap(s):
    """Table rows arrive as one enormous line; wrap without splitting code spans."""
    out = []
    for para in s.split("\n"):
        if not para.strip():
            out.append("")
        elif para.lstrip()[:2] in ("- ", "* ") or para.lstrip()[:1] in ("|", "#", ">"):
            out.append(para)          # list/table/heading: leave alone
        else:
            out.extend(textwrap.wrap(
                para, width=88, break_long_words=False, break_on_hyphens=False))
    return "\n".join(out)

def hook(body, n=95):
    t = re.sub(r"\*\*|`", "", body)
    t = re.split(r"(?<=[.!])\s", t)[0]
    return (t[: n - 1] + "…") if len(t) > n else t

for f in findings:
    nar = narrative.get(f["id"], [])
    txt = [f"# {f['id']} [{f['cls']}][{f['sev']}]", "",
           f"- Class: **{f['cls']} — {CLASS_NAME[f['cls']]}**",
           f"- Severity: **{f['sev']}**",
           f"- Sites: {f['cite']}",
           f"- Register row: `docs/audit/findings.md:{f['line']}` (canonical)", "",
           "## The finding", "", wrap(f["body"]), ""]
    if nar:
        txt += ["## Adjudication notes from the archive", ""]
        for b in nar:
            txt += [wrap(b), ""]
    txt += ["---", "", "This file is GENERATED by `docs/audit/qwen/mkctx.py`. "
            "Edit `docs/audit/findings.md` (the row) or "
            "`established_context.md` (the notes), then re-run it.", ""]
    (OUT / f"{f['id']}.md").write_text("\n".join(txt))

# ---- 5. write one file per reusable rule --------------------------------
def slug(t):
    s = re.sub(r"^REUSABLE\s*[—-]\s*", "", t)
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:60]
rule_files = []
for n, (title, body) in enumerate(rules, 1):
    name = f"{n:02d}-{slug(title)}.md"
    (OUT / "rules" / name).write_text("\n".join([f"# {title}", ""] + body[1:] + [""]))
    rule_files.append((name, re.sub(r"^REUSABLE\s*[—-]\s*", "", title)))

# ---- 6. the index: the ONLY file a brief asks to be read in full --------
by_cls = collections.OrderedDict()
for f in findings:
    by_cls.setdefault(f["cls"], []).append(f)
sev_rank = {"High": 0, "Medium": 1, "Low": 2}
tally = collections.Counter(f["sev"] for f in findings)

idx = [
    "# Context index — PARE audit (READ THIS FILE IN FULL; it is the only one)",
    "",
    "Every finding below is CLOSED and already filed. **Do not re-file one.**",
    "",
    "Open ONLY the files your brief names, plus any whose one-line hook below",
    "tells you it touches your surface. Each is self-contained and small. Do",
    "NOT read the whole directory, and do not read `carry_context.md` — it is",
    "the old whole-context file and it no longer belongs in a dispatch prompt.",
    "",
    f"Findings: **{len(findings)}** — "
    + ", ".join(f"{tally[s]} {s}" for s in ("High", "Medium", "Low") if tally[s]),
    "",
    "For the live tally and per-file prose, `docs/audit/findings.md`.",
    "Environment facts every dispatch needs: `context/seeds.md`.",
    "",
]
for cls, fs in by_cls.items():
    idx.append(f"## {cls} — {CLASS_NAME[cls]}")
    idx.append("")
    for f in sorted(fs, key=lambda f: (sev_rank.get(f["sev"], 9), f["num"])):
        idx.append(f"- **{f['id']}** [{f['sev']}] `context/{f['id']}.md` — {hook(f['body'])}")
    idx.append("")
idx += ["## Reusable rules (method, not findings)", "",
        "Read one only if your brief names it or its title bears on your task.", ""]
for name, title in rule_files:
    idx.append(f"- `context/rules/{name}` — {title}")
idx += ["", "## Verified reports (per-file rulings; open on demand)", "",
        f"{len(reports)} reports in `docs/audit/qwen/verified/`. Open one only to",
        "check a ruling already made for another file.", ""]
(OUT / "INDEX.md").write_text("\n".join(idx))

# ---- 7. seeds, lifted verbatim so a brief need not restate them --------
est = (ROOT / "qwen/verified/established_context.md").read_text().splitlines()
s = next(i for i, l in enumerate(est) if l.startswith("## Seeds"))
e = next(i for i, l in enumerate(est) if l.startswith("## Confirmed findings"))
(OUT / "seeds.md").write_text("\n".join(est[s:e]).rstrip() + "\n")

w = lambda p: len(p.read_text().splitlines())
print(f"findings:  {len(findings)} files")
print(f"rules:     {len(rule_files)} files")
print(f"INDEX.md:  {w(OUT/'INDEX.md')} lines   <-- the only full read")
print(f"seeds.md:  {w(OUT/'seeds.md')} lines")
sizes = sorted((w(OUT/f'{f["id"]}.md'), f["id"]) for f in findings)
print(f"finding files: min {sizes[0][0]} ({sizes[0][1]}), "
      f"median {sizes[len(sizes)//2][0]}, max {sizes[-1][0]} ({sizes[-1][1]})")
print(f"narrative attached to {len(narrative)} of {len(findings)} findings")
