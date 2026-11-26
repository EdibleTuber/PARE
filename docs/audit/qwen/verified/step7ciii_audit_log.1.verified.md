# Verified: step 7c-iii — the audit log

- Repo: PARE, `main`, HEAD `468e8d1`. Installed `agent_core` 1.13.0.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 328-line RETURN,
  exit 0, **390 seconds**, under `dispatch.sh`'s watchdog.
- Read-receipt: `INDEX.md` `wc -l = 111` — **correct**.
- Reviewer outcome: **four findings** (one Medium, three Low), full field-by-field
  enumeration of the audit row, and the comparison store found unaided.
- Synthesis outcome: **four findings filed — but not the same four.** One confirmed
  as written, one confirmed with its census widened, one re-filed with measurements
  that contradicted its own numbers, and one followed upstream to a larger finding
  the reviewer did not reach.

| Reviewer | Disposition | Filed as |
|---|---|---|
| F1 `session_guid="pending"` [Medium] | **Symptom of something larger** | folded into **X8 [Medium]** |
| F2 `args` redaction claim [Low] | **Confirmed**, census widened to both repos | **W17 [Low]** |
| F3 audit modes left to umask [Low] | **Re-filed with measurements**; its numbers were wrong in the direction that mattered | **S5 [Low]** |
| F4 module docstring claims [Low] | **Confirmed in full** | **W16 [Low]** |

## The main result: a placeholder led to an absent security control

The reviewer filed `session_guid="pending"` as an audit defect — trails cannot be
grouped by session. That is true, and it stops one level too early.

The field's own docstring (`agent_core/workers/types.py:376-378`) names its source:
"The daemon-session boundary GUID, stamped per entry so audit trails group cleanly by
session (§4.10.1)." §4.10.1 (`specs/2026-05-12-pare-v1-design.md:253-268`) is **not
an audit feature.** It is the prompt-injection boundary: "Every worker tool result
rendered into LLM context is wrapped" in `<untrusted-content id="{session-guid}">`,
with four system-prompt rules telling the model to treat the contents as data. `:250`
lists it as defence 4 of 4.

**The primitive was built, the sibling agent uses it, and PARE calls none of it.**

- `agent_core/boundary.py` exports `generate_guid` (`:19-21`),
  `SANITIZATION_SYSTEM_PROMPT` (`:24-32` — the four rules) and `wrap_untrusted`
  (`:35-42`). Its docstring (`:13-14`) calls itself "the canonical location for the
  primitive."
- **PAL uses all three**: `/mnt/secondary/PAL/pal/summarizer.py:12` imports them,
  `:65` calls `wrap_untrusted`, `:68` installs the prompt as a system message.
- **PARE imports none.** `grep -rn boundary --include=*.py pare/ scripts/ bench/`
  returns only unrelated prose uses of the word. `pare/prompts/system.md` is 183
  lines and contains none of `untrusted`, `injection`, `as data`, `never as
  instruct`, `boundary`, `guid`.
- Worker results reach the model at `pare/agent.py:787` and `:818` through
  `conv.add_tool_result`, unwrapped and unmarked — frida output, mitm flow bodies,
  `static_*` decompiler output from an attacker-authored APK, device console text.
- `agent_core/utils/sanitizer.py`, whose `:93` strips the guid out of content so
  injected text cannot forge the closing tag, is also unused by PARE.

Filed **X8 [Medium]**. The diagnostic shape is X6's exactly: the codebase already owns
the right defence, and applies it everywhere except here.

### Why rule 19 does not cover it

This was checked before filing, because the spec does contain a risk acceptance. §1:
"Malware analysis is **not** a target use case for v1; the defenses are calibrated for
'the LLM might misinterpret messy decompiled output' rather than 'an attacker is
actively trying to exfiltrate via prompt injection.'" That is a real, reasoned
decision, and almost certainly why nobody noticed.

**But a risk the spec declines to defend is not the same object as a control the spec
specifies.** §4.10.1 is a deliverable, listed among the defences, whose primitive was
then built and adopted by the other consumer of the same library.
Specified-and-not-built is a gap; accepted-and-documented is a ruling.

### Why Medium and not High

Written into the row so it can be disputed. PARE's corpus is store-reviewed and
vendor apps (§1). The marginal consequence is a steerable model, not a direct
operator-deception primitive. Every step downstream is already gated or already
filed: a steered model reaching a `high`/`critical` tool still lands on an operator
prompt (`risk_pool.py:513`), and the deception available *at* that prompt is X1/X4.
It is Medium rather than Low because the control is absent entirely rather than weak,
the library ships it, and the one-sentence calibration in §1 is doing load-bearing
work that no code or comment in `pare/` repeats.

## S5 — the permissions question the step was scoped around

`audit.py:24` `self._directory.mkdir(parents=True, exist_ok=True)` — no `mode=`.
`:29` `with path.open("a", encoding="utf-8") as f:` — no mode. Both take the umask.

**MEASURED, not predicted:** `drwxrwxr-x 775 edible:edible
/home/edible/.local/share/pare/audit`, log files `-rw-rw-r-- (0664)`.

The contrast is in the same installed package: `agent_core/capture/store.py:91-94`
sets `mkdir(mode=0o700)`, `root.chmod(0o700)` and `Path(db_path).chmod(0o600)`. The
capture store — same class of data — is coded for owner-only isolation. The
evidentiary record specifies nothing.

**The reviewer's numbers were wrong in the direction that mattered.** It predicted
`0755`/`0644` from "typically umask 0o022" and concluded "accessible to any user on
the system" — naming only readability. The measured `0664`/`0775` is
**group-writable**, on the tamper-evidence trail: a group member can rewrite audit
history. A predicted `0644` cannot show that. Severity stays **Low** because exposure
needs a second local account and `getent group edible` is empty on this host — but
the mechanism is worse than the reviewer's version of it.

## W16 and W17 — two docstrings asserting what no code does

**W16**: `audit.py:1-5` says "Per-project; PARE creates one AuditLog per active
project, writing to `~/.local/share/pare/projects/{project}/audit/…`". Both halves
false. PARE creates exactly one (`pare/agent.py:210`, inside the single `PareAgent`
from `pare/__main__.py:9`); the census of constructions finds only that plus two
one-offs into tmp dirs (`scripts/smoke_networked_frida.py:61`,
`scripts/live_worker_lifecycle.py:71`). And MEASURED: `~/.local/share/pare/` contains
exactly one entry, `audit/` — no `projects/` directory. It matters because the
capture store *is* per-project, so the wrong model is a plausible one to carry over,
and `types.py:343` reinforces it ("PARE's **per-project** audit log"). An auditor
following either docstring finds an empty path and may conclude "no audit log."

**W17**: `types.py:351-352` declares `args` with "PARE-controlled redaction is applied
before storing here." `grep -rniE redact` over `pare/`, `scripts/`, `bench/` and all
of installed `agent_core/` returns exactly two lines — that docstring, and
`utils/sanitizer.py:93`'s unrelated guid strip. **There is no redaction function, so
there is no caller that could have forgotten to call one.** What reaches the field is
`copy.deepcopy(arguments)` (`risk_pool.py:456`, re-taken `:501`) → `args=snapshot`
(`:717`) → `model_dump_json()` (`audit.py:30`). The phrasing is the mechanism:
"PARE-controlled" assigns the duty to the consumer, which is how a library docstring
asserts a safety property holding nowhere. Third instance of the "safe because Y"
class after W4 and W7. It compounds S5 — the world-readable file contains unredacted
tool arguments.

## A reviewer predicted a file mode again, and the brief had forbidden it

7c-i's brief asked for a measurement and got a prediction; PROTOCOL.md and `rules/22`
were updated. **This** brief said in bold "Do not predict such a value… say that
measuring it belongs to synthesis," and Q2's format line repeated it.

The reviewer **complied in Q2** — correctly naming the umask as the decider and
marking the result a machine measurement — **and predicted anyway in F3's body.**

The instruction held where it was asked and leaked where the model was arguing rather
than reporting. Recorded as `rules/24`: restate the prohibition *inside the
findings-block instruction*, not only in the preamble and the questions.

## Verified and ruled out, not filed

- `"append-only JSONL with daily rotation"` (`audit.py:20`) — accurate; rotation is a
  new file per UTC day (`_today_utc`, `:14-16`), not truncation.
- `args` receiving a verbatim deep copy — correct behaviour for an audit log. The
  defect is the docstring (W17), not the copying.
- `QUICKSTART.md:124-125` — the one accurate operator-facing statement of the path and
  `PARE_AUDIT_DIR`. Cited in W16 as the correct wording that already exists. `DEPLOY.md`
  does not mention the audit log; nothing anywhere states who may read it.
- `recipe_id` and `parent_call_id` — declared in `AuditEntry`, never set by any
  caller. Benign reserved fields; noted, not filed.
- No test pins any of this. `tests/test_register_tools.py:36` only redirects
  `cfg.audit_dir`; `tests/test_frida_wire_tier_e2e.py:55,74` replaces `AuditLog` with
  a mock that never touches disk. Both read and confirmed.

## Note on the dispatch

390 seconds. The field-by-field table in Q3 is the most useful single artifact any
dispatch has produced — it is what made F1's thread visible, and it found the
comparison store in Q4 unaided. Its one error was supplying a number it could not
read, in the one section where the brief's prohibition was not restated.

**X8 is not on this step's surface, and that is deliberate.** 7c-iii was scoped to the
audit log; X8 is filed in the X table with "FOUND ADJACENT TO THE SURFACE" in its
body. Third time this audit's best result came from a thread leading off a tightly
scoped brief (W11/W12 from 7b-i, the `html: False` verification from 7c-ii, X8 here).
Tight scoping is what makes the thread visible.
