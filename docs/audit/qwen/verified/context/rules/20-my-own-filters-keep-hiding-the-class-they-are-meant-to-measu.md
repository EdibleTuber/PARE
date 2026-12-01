# REUSABLE — my own filters keep hiding the class they are meant to measure


Third instance in one session, after `mkbrief.py`, `sweep_rejects.py`, X6's citations
and the p6a recovery:

1. The strict row regex `^\| ([AOQDSWXI])(\d+) \|` counted 38 findings against 39,
   because `D2`'s ID cell read `| D2 (FINALIZED by dispatch 52) |`.
2. `pgrep -f 'opencode run --agent'` matched the harness's own `bash -c` wrapper,
   whose command line contains the script's text — so `dispatch.sh`'s serial guard
   refused on behalf of the launcher asking it.
3. `grep -rn 'risk_pool\.py:[0-9]' | grep -vE '\.py:'`, meant to isolate non-Python
   citations, returned ZERO — because the citation itself contains `.py:`, so the
   filter stripped every line including the YAML ones it existed to find.

RULE: a filter defined by the thing it excludes must be tested against a case it is
supposed to KEEP, not only against the output looking plausible. All three printed a
clean, believable number. Two were caught only because another measurement disagreed.
