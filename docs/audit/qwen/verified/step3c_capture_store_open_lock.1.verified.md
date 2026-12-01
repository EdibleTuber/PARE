# Verified: step 3c — the capture store's ascent, lock and lifetime

- Repo: PARE, `main`, HEAD `a0ebf1f`. Installed agent_core 1.13.0.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 261-line RETURN,
  exit 0, **495 seconds**, under `dispatch.sh`'s watchdog.
- Read-receipt: `INDEX.md` `wc -l = 123` — **correct**.
- Reviewer outcome: **two findings (F1, F2)**, ten claims reported checked-and-correct,
  both censuses answered with counts and a methodology line.
- Synthesis outcome: **both reviewer findings REFUTED, each with a measurement**; the
  clean result on ascent and lock is **CONFIRMED by reading every cited line**;
  **Q12 [Low]** and **W19 [Low]** filed, neither of them in the report.

## The surface, confirmed

**The ascent.** `agent_core/capture/project.py:6-20`. Walks `[cwd, *cwd.parents]`
(`:14`), breaks on `d == home or d == d.parent` (`:15`), matches
`(d / marker).is_dir()` (`:17`), returns `d/marker/"capture.db", True` (`:18`) or the
XDG per-channel fallback (`:19-20`). Marker defaults to `.pare` (`pare/config.py:42`).

The stop-order is the thing worth checking and it is **deliberate**: `:15` breaks
before the marker test at `:17`, so a `.pare` directory sitting exactly at `$HOME` is
never matched. That is not an off-by-one — the docstring at `:8-10` states it in its
own words, "stopping before $HOME (**a marker exactly at $HOME is ignored**)". Rule 19.
I went looking for this specific defect and found the code had already answered it.

**The lock.** Exactly one, and the census is right: `fcntl.flock(fh.fileno(),
fcntl.LOCK_EX | fcntl.LOCK_NB)` at `pare/capture_store.py:87` on `.pare/daemon.lock`
(`:84`). A second holder gets `OSError` immediately (non-blocking), converted to a
`RuntimeError` that names the path and says what to do (`:90-93`). **The exception path
closes the handle at `:89` before raising** — read and confirmed, no fd leak. Released
in `close_all` (`:131-135`), whose `except Exception: pass` is correct here because a
close failure during shutdown must not mask the shutdown.

**The lifetime.** `resolve()` is synchronous end to end, called from `_bind_store`
(`pare/agent.py:155-161`), a `@contextmanager` entered at `:534`, `:562` and `:576`.
One store per resolved `db_path`, cached at `:73`.

## Both reviewer findings refuted — and the measurement is the whole argument

**F1 — `CaptureStore.open` on the event loop.** The mechanism is real: `:64` is a plain
synchronous call from `_bind_store`, no `to_thread`, no executor hop, and it does
`mkdir` + `chmod` + `sqlite3.connect` + two PRAGMAs + `executescript`
(`agent_core/capture/store.py:91-98`). So the reviewer read the code correctly.

What it did not do is size it. **MEASURED (n=15, median): 12.25ms cold — a brand-new
project root — and 0.37ms warm.** Once per `db_path` per daemon lifetime, because `:73`
caches. The comparison that settles it is the project's own threshold: the spec that
moved capture WRITES off the loop opens by quantifying the stall it existed to fix —
`docs/superpowers/specs/2026-09-19-on-loop-capture-write-design.md:6`, "Task 3 measured
the equivalent stall at 0.401s late against a 0.4s write." F1 is 33x below the number
that justified a redesign, and it fires once rather than per tool result. **Below the
filing bar, and now closed with a number instead of a judgement**, so it does not come
back.

Worth recording because it cuts the other way: the codebase already knows this open
costs something. `resolve_db_path`'s docstring (`:38-45`) exists precisely to avoid
"paying to open a main-thread connection there" for `handle_other`. The cost is known,
priced, and routed around where it mattered.

**F2 — the 5s join blocking shutdown.** Two independent refutations.

1. **The arithmetic is wrong.** The row claimed "up to N*5 seconds" for N stores.
   MEASURED: `close_all()` over **21 healthy stores = 40ms**, ~1.9ms each. A
   `join(timeout=5.0)` costs 5s only when the writer never answers `_SHUTDOWN`, and
   that case logs itself (`store.py:263-267`). A timeout is not a cost. Bounded
   externally too: `TimeoutStopUSec=1min 30s`, measured live from systemd.
2. **The wait is load-bearing.** It is the R4 durability drain.
   `pare/capture_store.py:107-119` spells out that a failed write must not be silent
   and that this only holds if the call does not return before the commit. Removing or
   deferring the join reintroduces exactly the loss it prevents. A diff cannot tell a
   careless synchronous wait from a durability guarantee; only asking what breaks if it
   goes can.

## Q12 [Low] — the growth the measurement exposed

Measuring F1 raised a different question: the fallback db is keyed per **channel**
(`project.py:19`, `f"{channel_id}.db"`), and `pare/cli.py:36-50` mints a fresh channel
per launch. So outside a project every launch is a new `db_path` → a new store → and
per `agent_core/capture/store.py:78-85`, a new `capture-store-writer` thread with its
own sqlite connection. `_cache` is written at `:73` and cleared only by `close_all`
(`:130`) at shutdown: no eviction, no ceiling, no TTL.

**MEASURED with a control:** 20 launches from a marker-less cwd → 20 cache entries, 20
writer threads, 20 db files, 20 distinct paths. The control is what makes it
attributable: the same channel resolved twice returns the identical object and grows
the cache by exactly 1, so the cache is correct and `channel_id` uniqueness is the
whole mechanism. Inside a project there is no growth — all channels on one root
collapse to one store.

Low: threads are idle, the cost is fds/memory/files, and it needs repeated launches
from outside any project against a long-lived daemon (`Restart=always`).

## W19 [Low] — one `active_slug` for a deliberately multi-project daemon

`pare/agent.py:315` publishes `active_slug=self._active_slug()`, and `:329` derives it
from `last_db_path` — a plain instance attribute (`pare/capture_store.py:35`) that every
channel overwrites at `:60`. Fourteen lines above, `pare/agent.py:76-80` makes the store
a `ContextVar` and says why: "so concurrent channels on the one daemon never see each
other's store." The store is per-channel by design; the project identity answering the
same question is global by accident. The module docstring confirms multi-project is the
designed-for case (`pare/capture_store.py:3-4`).

## Rule 19 was checked three times and waived nothing

The ascent's `$HOME` behaviour IS covered — stated, with the consequence spelled out —
so it was not filed. Q12 and W19 are not: `project.py:9-10` documents the per-launch
*path*, never the per-launch *retention*; `_active_slug`'s "Best-effort by design"
(`:323-327`) justifies `None`-versus-dead, not ambiguity among several live projects.
The test now in the archive as a rule: if the rationale would still be true after the
gap were fixed, it was never a justification for the gap.

## What the reviewer did well, and the one pattern to keep correcting

Both censuses came back as censuses — a count, a methodology line, and in Q4 a
"owns-or-receives" column per holder. That is rule 26 working for the second dispatch
running. It also found the files unaided after four failed globs, falling back to
`find` on its own.

Its two findings share one shape: **it read the code correctly and then asserted a
magnitude it had no way to obtain.** It has no shell, which the brief said, and the
brief told it to hand such values to synthesis — it did so for file modes and did not
for elapsed time. Worth carrying into the next brief: "a duration is a machine
measurement too" belongs next to the mode instruction, because a timeout constant
looks like a readable fact and is not one.

## Not claimed

Whether any consumer of the heartbeat treats `active_slug` as authoritative;
`tests/test_heartbeat.py:50` pins only that the beat carries it. The `$HOME`-ceiling and
filesystem-root branches of the ascent remain unpinned by any test — the reviewer's
"not pinned" list is correct on both and is adopted rather than re-derived.
