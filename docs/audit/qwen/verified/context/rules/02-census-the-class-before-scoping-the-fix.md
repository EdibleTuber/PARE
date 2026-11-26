# REUSABLE — census the class before scoping the fix


The reviewer swept `grep 'risk_pool\.py:[0-9]'` and reported "exactly 4 hits, all
stale". Correct, and the right instinct — but the class is *citations into agent_core*,
not *citations into risk_pool.py*. Widening the regex to
`agent_core/[a-z_/]+\.py:[0-9]` plus the bare-filename form found a fifth stale cite
in `pare/agent.py:515`, a CLOSED file.

But the widened sweep also found the opposite of what W8 would have predicted: of 26
agent_core citations, only 5 are stale. `cli.py` (13 cites), `client.py` (5),
`daemon.py` (2) and `runtime.py` (1) are all still exact, because those files did not
move at the cited spans. 21 of 26 survived.

That census changed the finding. Without it the fix reads "stop citing dependencies",
which is wrong and would delete 21 accurate, useful pointers. With it the fix reads
"nothing re-checks the citations when the pin moves", which is the actual defect.
SWEEP THE CLASS, then COUNT THE CLASS — the hit RATE is evidence, and a low rate is a
finding about the fix, not a weaker finding.
