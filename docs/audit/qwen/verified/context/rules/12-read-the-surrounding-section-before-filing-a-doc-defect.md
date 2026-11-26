# REUSABLE — read the surrounding section before filing a doc defect


The step-6b reviewer filed D6 [Medium] against `QUICKSTART.md:161` — "wrong env var
name and wrong default URL" — because it names `PARE_ARCTIC_BASE_URL` and a
`127.0.0.1:2929` default that do not exist in product code. Both halves are true about
product code and the finding is still REFUTED, because `:155-163` sits under the
heading "Two things look like a broken install but are not" and the sentence is about
**the test suite**, not configuration: "Some tests run against a live ArcticBase when
one is reachable at ...". Measured: `tests/test_project_slug_arcticbase.py:26` really
does read `PARE_ARCTIC_BASE_URL` with default `http://127.0.0.1:2929/api`. The doc is
accurate.

RULE: a documentation claim is only wrong relative to what it is ABOUT. Read the
section heading and the sentence's subject before checking it against code — a true
statement about tests looks identical to a false statement about production until you
do. The residue was worth more than the finding: checking it produced Q11, a real
inconsistency in the suite that the reviewer walked straight past.
