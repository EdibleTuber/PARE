# REUSABLE — a recovery method can be blind to exactly the rows worth having


Synthesis reported 17 p6a summary rows to the session. There are **23**. The method was
`reflow.reassemble`'s `other` bucket plus a trailing-comma repair, and it structurally
cannot see a row whose `defaults_differ` is `[]` — an empty list has no trailing comma,
so such rows never enter `other`. It silently dropped the six rows that did not need
the repair, and those six were the interesting subset (six of the eight undocumented
keys, and all six turned out to be p6a errors).

Correct method: group the `not_json` fragments by `summary_key`, strip trailing commas,
and use `json.JSONDecoder().raw_decode` so each group stops at its own closing brace.
23 of 23 parse.

FOURTH broken-ruler instance of this audit, after `mkbrief.py`, `sweep_rejects.py` and
X6's own citations. The pattern is always the same shape: a filter defined by the
defect it repairs cannot see the instances that lack the defect. When a recovery or
sweep is keyed on a symptom, measure the population independently of that symptom.
