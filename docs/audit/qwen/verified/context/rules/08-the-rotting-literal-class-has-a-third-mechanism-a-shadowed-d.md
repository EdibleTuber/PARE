# REUSABLE — the rotting-literal class has a third mechanism: a shadowed default


W7 was a mechanism claim wrong when written. W8 and W9 were line numbers broken by a
change in another repo. D3 is neither: `.env.example:5` was EXACT when written —
`git show 41f8fa8:pare/config.py` shows `PAREConfig` carried only `apk_re_agents_url`
at the time, so the effective `model` default came from `BaseConfig`
(`agent_core/config.py:31`, still `"Qwen3.5-35B-A3B-Q4_K_M"` today) and the file matched
it. PARE later added its own `model` at `pare/config.py:30`, SHADOWING the parent, and
the mirror was never revisited.

So the class now has three mechanisms: wrong-when-written, coordinate drift, and
**value drift by shadowing**. The third is the hardest to see, because nothing in
either file changed — a field appeared in a subclass. When checking a documented value
against code, check whether the field is inherited and whether the subclass overrides
it; comparing against the first definition found is not enough.
