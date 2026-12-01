# Verified: step 7c-ii — the bench poweroff path

- Repo: PARE, `main`, HEAD `385beb1`. ArcticBase at `bbf9a7e`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 252-line RETURN,
  exit 0, **435 seconds**, under `dispatch.sh`'s watchdog.
- Read-receipt: `INDEX.md` `wc -l = 110` — **correct**.
- Reviewer outcome: **zero findings**, sixteen claims reported checked-and-correct, all
  ten of the rule file's own premises tested individually, and a ten-item list of what
  can be settled only on the Pi.
- Synthesis outcome: **the clean result is CONFIRMED on substance**; one sub-claim is
  **REFUTED in the reassuring direction**; **S4 [Low]** filed. The cross-repo claim this
  surface rests on is now **measured, not read**.

## Why this step existed

`deploy/polkit/50-pare-poweroff.rules` grants the `pare` user passwordless power-off, and
states its own safety argument at `:22-27` under "THE REACHABILITY ARGUMENT THIS RESTS
ON", closing: "re-read both before widening the bind or relaxing the origin check." The
step was that re-reading.

## The main result: `html: False` holds, and it had never been checked

Three places in PARE assert that model-authored markdown is safe inside ArcticBase's
un-sandboxed, same-origin iframe **solely** because markdown is rendered with
`html: False`:

- `bench/status_server.py:549-552` — "The artifacts design leans entirely on markdown
  being rendered with `html: False` to keep script out of that frame."
- `pare/arcticbase.py:10-14` — "`md` is safe solely because ArcticBase renders it with
  markdown-it configured `html: False`."
- `docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md:76-94` — "It rests
  entirely on `html: False`."

**The register had never adjudicated it.** A grep for the claim across `findings.md` and
`established_context.md` returned nothing before this step. Three live assertions of a
safety property, none verified — the pattern that has already produced two findings in
this audit.

**It holds.** Verified three ways:

1. **Census, not examples.** `grep -rn 'MarkdownIt(' --include=*.py` over ArcticBase
   finds exactly three construction sites — `api/render.py:22`, `api/workbenches.py:507`
   and `:511` — and all three pass `{"html": False, ...}`. There is no fourth render
   path. `render.py:36` `_md = _make_md()` is the module singleton used at `:205`, so
   the configured object is the one that renders.
2. **What is enabled cannot reintroduce raw HTML.** `table` and `strikethrough`
   (`render.py:22-24`), plus `mdit_py_plugins.tasklists` (`:27-29`, in a try/except that
   degrades to literal text if absent). Tasklists emits generated `<input>`, not caller
   HTML.
3. **Measured.** The config replicated verbatim and fed 20 hostile payloads: raw
   `<script>`, `<img onerror>`, `<svg onload>`, `javascript:` links in six encodings
   (plain, mixed case, `&#106;` entity, tab-split, newline-split, leading space),
   reference-style `javascript:` links, bare-`javascript:` linkify, `data:text/html`,
   `data:` image src, attribute-break attempts through link title and image alt, an HTML
   comment prefix, `<iframe>`, and HTML inside both a tasklist item and a table cell.
   **Zero produced dangerous markup.**

The no-sandbox half is also a census, not a sample: exactly two `<iframe>` in
`frontend/src` (`lib/themed/MdViewer.svelte:32`, `lib/themed/HtmlViewer.svelte:32`), and
`grep -rn sandbox frontend/src` returns **0**. The PARE comments are accurate about the
container as well as the renderer.

**The one thing not settled**, stated rather than glossed: this was tested on
`markdown-it-py 4.2.0`. ArcticBase pins `markdown-it-py>=3.0`
(`backend/pyproject.toml:12`) — a floor with no ceiling — and what is installed on the
ArcticBase host is not checkable from here.

## My own first filter was wrong, and that is worth recording

The first pass judged leakage by substring (`onerror=`, `javascript:`, `<script`) and
reported **8 of 13 payloads as LEAKS**. Every one was escaped text:
`&lt;img src=x onerror=&quot;…` matches `onerror=` and is inert, and
`[click](javascript:alert(1))` left as literal text is the defence *working*.

Rewritten to parse the output with `HTMLParser` and judge real tags, real `on*`
attributes and real URL schemes — and given a **true-positive control**: the same judge
run against `html: True`, where it flags `<script>`, `onerror=` on `<img>`, and a
`javascript:` `src` on `<iframe>`. Only then is a "safe" verdict worth anything.

Sixth instance of the filter class in this audit, and the first in the over-reporting
direction. Rule 20's inverse: over-reporting blinds as effectively as under-reporting,
because the next reader cannot tell which of the eight was real.

## The rule file's ten premises are each true

Re-checked individually, including the one the reviewer reasoned correctly but did not
cite: the enclosure argument (`DEPLOY.md:52-53`), `User=pare` with no TTY
(`bench/systemd/pare-bench-status.service:20`), both logind action ids granted (`:32-33`),
**`PAMName=login` on the KIOSK unit, not the status unit** (`pare-bench-kiosk.service:43`
— now on record), the grant scoped to `subject.user === "pare"` and power-off only
(`:29-34`: not reboot, not suspend, not hibernate), the loopback bind (`service:27-28`),
and the cross-origin refusal (`status_server.py:597-603`).

## S4 [Low] — nothing enforces any of them

The same fact lives in **four independent copies that must agree and are never
compared**: the unit's `--bind 127.0.0.1 --port 8080` (`:27-28`), `ALLOWED_ORIGIN` at
`status_server.py:539`, a third hardcoded copy at `tests/test_bench_status.py:415`, and
the rule file's prose premise. Measured: **no test reads the unit file, none pins
`--bind`, and `grep -rln polkit tests/` is empty.** So
`test_a_same_origin_post_powers_off` (`:412`) passes unchanged if the unit is edited to
`--bind 0.0.0.0`, because the test supplies the `Origin` header itself. The suite cannot
distinguish a loopback deployment from a wide one — which is precisely the change the rule
file names as the one that turns this into remote power-off.

No live exposure today: the unit binds loopback, the origin check is correct, the grant is
narrow. The fix shape is one the repo already owns — `tests/test_risk_overrides_coverage.py`
turns a hand-maintained config fact into a hard check; the same applied here converts
"re-read both" from a request into a gate.

## The refuted sub-claim, which matters more than the verdict

The reviewer's Q3 Direction 1: with a wide bind, "a remote attacker on the network could
POST to the endpoint, but their browser would send `Origin: http://<attacker-site>`, which
would be rejected."

**An attacker does not use a browser.** `curl` sends no `Origin`, takes the
`origin is None` arm (`status_server.py:560`), and halts the machine. The docstring's own
justification for that arm (`:556-558` — "curl-from-the-Pi is the operator, who can run
`systemctl poweroff` anyway") is sound *only while the bind is loopback*. The two halves
of the defence are mutually load-bearing, and only one of them is a code-level check.

Ruling for later steps, now in the archive: **when a report reasons about an attacker,
check whether it has quietly assumed a browser.** A header "a browser always sends" is
absent from every non-browser client.

## Ruled out, not filed

- The `Origin: None` acceptance itself — documented with its reasoning (rule 19). S4 is
  about the unpinned precondition, not the acceptance.
- `data:` and `javascript:` schemes reaching the frame — measured blocked, 20 cases.
- The `--port`-only mismatch (the reviewer's Direction 2) — a loud false negative: the
  operator's button stops working, which announces itself, and it is subsumed by S4's fix.

## Not host-checkable

`ping -c1 100.97.133.126` → 100% packet loss, measured at filing. The reviewer's ten-item
Q5 list is adopted wholesale as the step-5 hand-over for the Pi: polkit rule installed and
reloaded, `pare` user exists and holds the grant, kiosk actually running,
`NoNewPrivileges`/`ProtectSystem` enforced at runtime, group membership. None of it was
settled here, and none of it is claimed.

## Note on the dispatch

435 seconds. The reviewer followed the cross-repo dependency into another repository
unaided, found both halves of it, and cited them correctly — the strongest independent
work of any dispatch so far. Its Q5 list is better than the one the brief asked for. The
single place it erred is the single place it reasoned about an adversary instead of reading
code.
