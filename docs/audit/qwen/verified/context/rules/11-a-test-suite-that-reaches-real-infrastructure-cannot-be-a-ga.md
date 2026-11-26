# REUSABLE — a test suite that reaches real infrastructure cannot be a gate


Q9's real cost was not the 62 failures; it was that the suite could not be used to
verify anything, which is what blocked every fix round in this audit. The product
behaviour is CORRECT and documented (`pare/tui/app.py:123-138` resolves the pane
endpoint operator-first, deliberately). The defect is purely that nothing in `tests/`
or any conftest pins that resolution, so a dead host three network hops away decides
the suite's outcome.

RULE: when a test suite's result depends on external reachability, that is a finding in
its own right even though every individual test is well written, and it outranks the
failures it causes. Look for the isolation seam before diagnosing the failures.
