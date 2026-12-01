# REUSABLE — a pin built from a benign fixture cannot see the fix it is pinning


`tests/test_publish_artifact_descriptor.py:68` pins
`EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."` against the
path `/mnt/bench-store/dump.bin` (`:49`). `shlex.quote` is the IDENTITY function on
that string. So the pin passes against the defective code AND against the corrected
code, and no test in `tests/` builds the line from a metacharacter path.

This is the "assertion made vacuous by test setup" shape the project's own rules warn
about, in its most deceptive form: the test is not weak-looking, it pins an exact
string, and it covers the right function. The fixture is what makes it blind.

RULE: for any test pinning the output of a quoting, escaping or sanitising step, check
that the fixture actually EXERCISES the transformation. If the transformation is the
identity on the fixture, the pin tests the concatenation and nothing else. It belongs
with the broken-ruler instances (`mkbrief.py`, `sweep_rejects.py`, X6's citations, the
p6a summary-row recovery) — a check that cannot see the class it exists to protect.
