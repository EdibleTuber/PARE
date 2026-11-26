# REUSABLE — name the commit that broke a rotting literal; the diff is the argument


W7 and W8 each established that a citation was exact when written. W9 went one step
further and found the breaking commit: PARE `49ba3bc` (2026-10-06, "build: require
agent_core v1.12.0 (artifact_host field)"), whose entire diff is
`pyproject.toml | 2 +-` — one line, `@v1.11.1` → `@v1.12.0`.

That single fact did more work than the rest of the dispatch. It REVERSED the
reviewer's Q-A conclusion, which had argued a versioned dependency is a LESSER hazard
than W8's cross-repo case because the break arrives as "a single reviewable pin-bump
commit in PARE". True in the letter; useless in effect. Nothing in a one-line
pyproject diff can surface five stale docstrings in three other files, and the commit
message names an unrelated field. The break is invisible from BOTH sides: the
agent_core commit never touches PARE, and the PARE commit never touches the citing
files. The hazard is EQUAL to W8's and in one respect worse — the causing diff looks
trivially safe, so it passes review by construction.

RULE for the remaining dispatches and for step 6: when a citation has rotted, do not
stop at "exact when written". Run `git log -S` on the cited coordinate (or bisect the
pin) and name the commit. If that commit's diff could not plausibly have prompted
anyone to re-check the citation, say so — that is the finding's whole weight, and it
is the difference between "someone was careless" and "no review process could have
caught this".
