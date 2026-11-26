# REUSABLE — "fully adjudicated" is scoped to the questions that were asked


A file closed with zero findings is closed against the axis it was walked on,
not against every axis. Re-opening it on a different axis is not redundant
work and it is not a reversal of the earlier pass.

**Measured instance (step 3c, 2026-11-26).** `pare/capture_store.py` was
already fully adjudicated — 43 leads, 0 confirmed, recorded at
`findings.md:1846-1858` — and that pass examined `:73`
`self._cache[db_path] = store` and correctly cleared it as "a single
synchronous-path write with no interleaving." True, and it answers whether
concurrent tasks interleave. It does not answer whether anything is ever
REMOVED from that dict. Q12 came out of asking the second question of a line
the first pass had already read and cleared.

**The habit.** When a step re-enters a closed file, say which axis closed it
and which axis is now open, in the row. Async interleaving, resource
lifecycle, permission reachability and ordering are four different walks over
the same lines, and a clean result on one is silent about the other three.
