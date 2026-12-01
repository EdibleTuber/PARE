# REUSABLE — run the canonical instrument; a mirror of it inherits your assumptions


Measuring the recovery scope, synthesis wrote a script that "mirrors
`sweep_rejects.py`'s dedup and `mkbrief.py`'s locate, so the set this prints is
the same set those two count." It did not print the same set. The mirror said
**219 locatable across 10 files**; the canonical
`.venv/bin/python docs/audit/qwen/sweep_rejects.py` says **222 across 11**, and
the register had been carrying 222/11 correctly all along.

**The cause.** The mirror globbed `p5_claims__*` only. The sweep also covers the
other passes, and three locatable rows live there: two in
`p4_external_effects__pare_agent` (`pare/agent.py:196,197`) and one in
`p1_timeouts_waits__pare_tools__http` (`pare/tools/_http.py:89`). Per-file the
two instruments agreed EXACTLY wherever both looked — `app.py` 95, `uart` 5,
`protocol` 3, `read_vault_doc` 2 — so the dedup and locate logic really was
faithfully mirrored. **The scope was not, and scope is the part a mirror cannot
inherit, because it is the part you re-decide when you write the glob.**

**Consequence that mattered.** The agent.py sub-audit was built from
`p5_claims__pare_agent` and declared "all 103 deduped leads adjudicated". Two
locatable agent.py rows from another pass were outside it, so the claim was too
strong and had to be narrowed to "all CLAIM leads". The two rows turned out to
be quote-only POINTERS with empty `verdict`, `about` and `claim` — the p1/p4/p6
passes record code locations, not assertions — so nothing was mis-adjudicated,
but that was luck, not method.

**This is the third instance of one shape** (rule 40: a registry assembled from
two sources, one measured; rule 42: a claim with two halves, the hard one
verified). Here: **a corpus assembled from several passes, one pass globbed.**
The common tell is a set whose membership comes from more than one place, and
the common error is measuring the place you were already looking at.

**The procedure, cheap and decisive.** When a canonical instrument exists —
especially when the record you are correcting explicitly says "run
`sweep_rejects.py` for the live numbers" — RUN IT, and use a mirror only to
explain a number the instrument already gave you. If the two disagree,
reconcile to the last row before writing anything down: summing the
instrument's own column (`grep -oE "locatable=[0-9]+" | cut -d= -f2 | awk
'{s+=$1} END{print s}'` → 222) is what located the three missing rows in one
step, and no amount of re-reading the mirror would have.
