# Verified: step 6b — docs vs code, the operator path

- Repo: PARE, `main`, HEAD `1e92f40`. Reviewer: `reviewer-egpu` /
  `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 269-line RETURN, exit 0. `carry_context.md`
  measured 1213 — correct.
- Surface: `QUICKSTART.md` (173), `DEPLOY.md` (123), `deploy/arcticbase/README.md` (58).
- Outcome: **3 of 4 findings accepted (D5, D7, D8), 1 REFUTED (D6)**, plus **Q11**
  found by synthesis in the course of refuting it.

## Accepted

**D5 [D][Medium] — the documented drift check cannot see the thing that drifts.**
`DEPLOY.md:28-29` instructs `systemctl --user show -p FragmentPath --value pare-daemon`
and a `diff` against the repo unit. Verified against live systemd by synthesis:

```
FragmentPath=/home/edible/.config/systemd/user/pare-daemon.service
DropInPaths=/home/edible/.config/systemd/user/pare-daemon.service.d/manager-token.conf
```

`FragmentPath` is the main unit only. The installed unit is byte-identical to the repo
unit, so the documented check PASSES — while the token drop-in of S1, the only real
difference, is invisible to it. Medium stands: a verification step that reassures while
missing the delta is worse than no step, which is the same shape as `sweep_rejects.py`,
the audit instrument that could not see the class it existed to measure.

**D7 [D][Low] — the silent-ArcticBase policy is documented nowhere.** `pare/config.py:44-48`
states it deliberately; the only operator-reachable statement is CLI output at
`pare/commands/health.py:55-56`. A case-insensitive grep across `README.md`,
`ARCHITECTURE.md`, `QUICKSTART.md`, `DEPLOY.md`, `deploy/arcticbase/README.md` and
`docs/*.md` finds nothing. The reviewer's quote of the health line was a paraphrase;
the verbatim text is "arcticbase: not configured (set PARE_ARCTICBASE_URL) —
publishing is off; nothing was probed".

**D8 [D][Low] — "Minimum to set" omits the key most likely to be wrong.**
`QUICKSTART.md:61-67` lists three keys; `PARE_ARCTICBASE_URL` defaults to `""`
(`pare/config.py:48`) and fails as silence. Subsumed by S2 for fix purposes, but wrong
independently of S2.

## Refuted — D6, and the number is retired

The reviewer filed `QUICKSTART.md:161` [Medium] for naming `PARE_ARCTIC_BASE_URL` and a
`127.0.0.1:2929` default that do not exist in product code. Both halves are true **about
product code**, and the finding is still wrong: `:155` heads the section "Two things
look like a broken install but are not", and the sentence is about the TEST SUITE —
"Some tests run against a live ArcticBase when one is reachable at ...".

Measured: `tests/test_project_slug_arcticbase.py:26` does read `PARE_ARCTIC_BASE_URL`
with default `http://127.0.0.1:2929/api`. The doc correctly names both variables the
tests consult. **D6 is retired; the next D-class finding is D9.**

## Found by synthesis while refuting it — Q11 [Q][Low]

Checking which variable the live tests actually read produced a real defect the
reviewer walked past:

| file | variable | default |
|---|---|---|
| `test_health_arcticbase_live.py:12` | `PARE_ARCTICBASE_URL` | `http://127.0.0.1:2929` |
| `test_heartbeat_live.py:14` | `PARE_ARCTICBASE_URL` | `http://127.0.0.1:2929` |
| `test_arcticbase_client_live.py:19` | `PARE_ARCTICBASE_URL` | `http://127.0.0.1:2929` |
| `test_publish_finding_live.py:15` | `PARE_ARCTICBASE_URL` | `http://127.0.0.1:2929` |
| `test_project_slug_arcticbase.py:26` | **`PARE_ARCTIC_BASE_URL`** | **`http://127.0.0.1:2929/api`** |

Point `PARE_ARCTICBASE_URL` at a live ArcticBase and four of five live tests follow it
while the fifth silently keeps testing `127.0.0.1:2929/api`. The production variable is
`PARE_ARCTICBASE_URL` (`pare/arcticbase.py:42` `_URL_ENV`); the underscore form appears
in no product code. The doc is right and the suite is inconsistent.

## Also accepted from the reviewer's answers

- **Q-A** was answered correctly and is now D5.
- **Q-E** was handled as asked: the reviewer marked the bench Pi sections
  (`DEPLOY.md:35-117`) NOT HOST-CHECKABLE rather than guessing, and checked only the
  repo-side artifacts. Correct discipline.
- The reviewer correctly did NOT re-file S1 or S2, which the brief fenced off.
