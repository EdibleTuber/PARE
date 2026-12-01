# REUSABLE — a dormant defect can be MASKED by another, and that fixes the order


Dispatch 52's five findings are not independent and the reviewer filed them as if they
were. D3 (wrong model value) and D4 (wrong vault path, pointing at
`/home/edible/pal-vault-prod` which does not exist) have NO EFFECT today for exactly
one reason: the file they live in is never read (S2). Adding a dotenv loader to "fix"
S2 makes both live in the same commit.

RULE: before recommending a fix, ask what the broken thing is currently preventing. A
defect that makes other defects unreachable is load-bearing, and repairing it first
converts dormant documentation errors into behaviour change. State the ordering in the
finding, not just the findings.
