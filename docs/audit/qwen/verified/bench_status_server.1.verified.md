# Verified: bench_status_server p1+p2+p4+p5 (task 1/1)

(p3 for this file is `{"none": true}` — zero p3 leads. Synthesis-persisted
after spot-checks: the subagent's write tool was DENIED — 5th denied write
of the audit — and returned the full report in RETURN; this file records
that adjudication with synthesis corrections (see Notes): the escape
mechanism corrected (the RETURN said the server "sends a generic 500" — it
sends NO response at all), the unguarded region widened from the :186
fetch to the parse sites :180–:191, and the RETURN's F2/F3 (label
observations about the inventory pass) demoted to Notes. Synthesis
re-adjudicated all 68 leads with its own ranged reads over every cited
region (list in Notes) — no flips; p5 re-measured mechanically over the
input jsonl: 29 consistent / 5 cannot_tell / 0 contradicted. Mechanical
main-quote check at dispatch time (scratch
/tmp/opencode/pare-audit/quote_check_bench17.py, whitespace-normalized
exact-line or up-to-7-line span containment): 68/68 hits, 0 mismatches.)

## F1 [Q][Low] probe_heartbeat's second fetch and both payload parses sit outside every try — a transport or payload failure escapes past collect's except-ProbeError and the unguarded do_GET with NO HTTP response, and the kiosk blames the local status service

`probe_heartbeat` (:164–216) makes two fetches. The first (:171,
`fetch(f"{wb}/objects", timeout=PROBE_TIMEOUT)`) sits in the try at :170
whose `except Exception` (:172–174) converts any failure to a `ProbeError`
with a diagnostic. The second (:186,
`fetch(f"{wb}/objects/{oid}/content", timeout=PROBE_TIMEOUT)`) is outside
any try — the try at :170 closes at :174 — and so are the payload parse
sites: `json.loads(body)` :180, the `o["id"]` lookup :181,
`json.loads(body)` :189, and `float(payload.get("stale_after_seconds") or
180)` :191. Sibling contrast: `probe_arcticbase` guards BOTH its fetches
(:129–134 and :150–154 → `ProbeError`), and `probe_workbench_exists`
guards its fetch (:250–254 → `None`); `probe_heartbeat` is the only probe
with a bare second fetch.

Escape chain (synthesis, re-verified against the installed stdlib at
/usr/lib/python3.12): `http_fetch` (:346–351) converts only
`urllib.error.HTTPError` to a status tuple; a transport failure at :186
propagates as `URLError` (refusal/reset, or a request-phase timeout —
urllib wraps request-phase OSError in URLError, urllib/request.py:1346–
1347) or as a bare `TimeoutError` (body-read timeout). A malformed payload
instead raises `JSONDecodeError` (:180/:189), `KeyError`/`TypeError`
(:181), or `ValueError`/`TypeError` (:191). None of these is a
`ProbeError`, so the per-probe `except ProbeError` handlers in `collect`
(:363/:371/:379/:386) do not catch it, and it escapes the unguarded
`collect(...)` call in `do_GET` (:585–586). In the stdlib
`ThreadingHTTPServer` (main :644): a non-TimeoutError reaches
`socketserver.process_request_thread` (:685–696), whose `except Exception`
calls `handle_error` (:372–383) — traceback to stderr, connection closed,
NO HTTP response; a body-read `TimeoutError` is caught earlier, in
`http.server.handle_one_request` — the try at :403 covers `method()`
(:424) but the except (:426) is `except TimeoutError` only: `log_error` (a
no-op via the `log_message` override at :620–621) and `close_connection` —
again no response. Either way the connection dies unanswered. (The
subagent's RETURN described this as the server "sending a generic 500" —
wrong: nothing is sent, and a 500 would at least have been an answer.)

Consequence: the kiosk's `fetch('/status.json')` (:453) rejects, its
`catch` (:487–494) paints "LOCAL STATUS SERVICE NOT ANSWERING
(pare-bench-status)" (:491–492) — a remote transient (workbench host
briefly unreachable) or a malformed heartbeat payload is misattributed to
LOCAL status-service death, inverting the distinction the page exists to
preserve (docstring :5–10: the page lives on the Pi precisely because a
page served by the inference server cannot report that the inference
server is unreachable; "no network" vs "service down" is the line this
page keeps). Only the per-request thread dies: `ThreadingHTTPServer`
spawns a thread per connection, the service keeps serving, and the
kiosk's 10 s poll (`setInterval(poll, 10000)` :527) recovers on the next
tick. No data loss. Defensive gap in the same class as A1/A2/Q1
(unguarded defensive path; rare trigger; the consequence is a misattributed
banner, not lost data or a false pass) — hence [Q][Low].

Leads: p1:186, p4:186 (deduped — one finding; the p4:186 row's
`failure_handled_here: "yes"` is a mislabel, see Notes).

No test pins the :186 behavior: the `_hb_fetch` fake in
tests/test_bench_status.py (:147–155) returns 200 for both the /objects
and the content URL and never raises; the sibling pin
`test_a_refused_connection_is_an_arcticbase_failure` (:118–122) locks
OSError→ProbeError for probe_arcticbase's first fetch only.

## Ruled out

**p1 (7 of 8; p1:186 → F1):**
- p1:131 — probe_arcticbase's first fetch (:130–131); guarded by `except Exception` :132–134 → ProbeError with diagnostic.
- p1:151 — probe_arcticbase's UI fetch; guarded by `except Exception` :152–154 → ProbeError.
- p1:171 — probe_heartbeat's first fetch; guarded by `except Exception` :172–174 → ProbeError.
- p1:252 — probe_workbench_exists's fetch; guarded by `except Exception` :253–254 → None (unknown is not absent — by design, docstring :247–248).
- p1:342 — run_tailscale's `subprocess.run(..., timeout=5)`; guard-at-caller: probe_network's except group :87–105 → ProbeError (CalledProcessError carries stderr — the "start tailscaled" vs "grant the local API" difference, :340–341).
- p1:348 — http_fetch's `urlopen(url, timeout=timeout)`; by design: http_fetch propagates transport errors (URLError/TimeoutError) and converts only HTTPError to a tuple; every caller guards except the F1 region.
- p1:568 — the run_poweroff lambda's `subprocess.run(..., timeout=10)`; guarded by do_POST's `except Exception` :604–609 → 500 with the stderr detail.

**p2 (17, all part A — all by design):**
- p2-A:74 — parse_http_date's `except Exception` → None: an unparseable Date header means "no server clock" (§8.2 discipline); callers treat None as "age unknown" (:194–197).
- p2-A:89 — probe_network's FileNotFoundError → ProbeError with remediation ("tailscale is not installed or not on PATH" :90).
- p2-A:91 — probe_network's CalledProcessError → ProbeError carrying stderr (:92–95).
- p2-A:103 — probe_network's `except Exception` → ProbeError with diagnostic.
- p2-A:108 — probe_network's ValueError → ProbeError (tailscale status JSON unparseable).
- p2-A:132 — probe_arcticbase's first-fetch `except Exception` → ProbeError with diagnostic.
- p2-A:139 — version-parse ValueError → version "?" (best-effort; the health endpoint answered, so the probe succeeds — the claim permits this).
- p2-A:152 — probe_arcticbase's UI-fetch `except Exception` → ProbeError with diagnostic.
- p2-A:172 — probe_heartbeat's first-fetch `except Exception` → ProbeError with diagnostic.
- p2-A:253 — probe_workbench_exists's `except Exception` → None (docstring :247–248: unknown is not absent).
- p2-A:334 — _parse_iso's `except Exception` → None: a malformed ts means "age unknown" — the same clock-discipline rule as parse_http_date.
- p2-A:350 — http_fetch's HTTPError → returns the (code, body, headers) tuple: the 404-vs-transport design decision (probes check status; only transport errors raise).
- p2-A:363 — collect's network-probe `except ProbeError` → record and stop at the first failure (PROBE_ORDER :46; docstring :356).
- p2-A:371 — collect's arcticbase-probe `except ProbeError` → record and stop at the first failure.
- p2-A:379 — collect's heartbeat-probe `except ProbeError` → record and stop at the first failure.
- p2-A:386 — collect's project-probe `except ProbeError` → record (the fourth of four ordered probes; the optional workbench_exists check :389–391 still runs after it).
- p2-A:606 — do_POST's `except Exception` → 500 with the stderr detail (:606–608): a poweroff failure is surfaced, not swallowed (the noqa comment says so).

**p4 (8 of 9; p4:186 → F1):**
- p4:88 — probe_network's `run_tailscale(["tailscale", "status", "--json"])`; guarded by probe_network's except group :87–105 → ProbeError.
- p4:130 — probe_arcticbase's first fetch; guarded by :132–134 → ProbeError.
- p4:151 — probe_arcticbase's UI fetch; guarded by :152–154 → ProbeError.
- p4:171 — probe_heartbeat's first fetch; guarded by :172–174 → ProbeError.
- p4:251 — probe_workbench_exists's fetch; guarded by :253–254 → None.
- p4:342 — run_tailscale's `subprocess.run`; the row's `failure_handled_here: "no"` is correct — the guard is at the caller (probe_network :87–105).
- p4:348 — http_fetch's `urlopen`; by design: transport errors propagate to the callers; every caller guards except the F1 region.
- p4:567 — the run_poweroff lambda's `subprocess.run`; guarded by do_POST's `except Exception` :604–609 → 500 with the stderr detail.

**p5 (34):** (verdicts over the kept jsonl, measured: consistent=29, cannot_tell=5, contradicted=0)
- p5:14 — claim (probes run in order and stop at the first failure) is true of the code (collect docstring :356; the ordered try/except blocks :361–388); no drift.
- p5:18 — claim (time comes from the Date response header of a probe) is true of the code (`server_now = parse_http_date(date_header) if date_header else None` :142); no drift.
- p5:22 — claim (with no Date, age is "unknown" rather than computed from a clock we do not trust) is true of the code (:197); no drift.
- p5:23 — claim (stdlib only) is true of the code (imports :28–38 are all stdlib); no drift.
- p5:57 — claim (the probe timeout is 3.0 s) is true of the code (PROBE_TIMEOUT = 3.0 :57; the :56 rationale comment is a design note, not re-filed); no drift.
- p5:61 — claim (ProbeError is raised when a probe runs and finds something wrong) is true of the code (ProbeError docstring :60–61; raised e.g. :90); no drift.
- p5:67 — claim (probe state can be "ok", "FAIL", or "not checked") is true of the code (build_status :277–282); no drift.
- p5:128 — claim (probe_arcticbase yields the server's clock) is true of the code (`return f"ok (v{version}, UI served)", server_now` :161); no drift.
- p5:144 — claim (API answering is NOT the same as the page being servable) is true of the code (the second fetch :150–160 exists for exactly this); no drift.
- p5:195 — claim (the code never falls back to the Pi's clock for age calculation) is true of the code (:194–197); no drift.
- p5:212 — claim (the Date header is whole seconds and can round down below a sub-second ts) is true of the code (the clamp `age = max(0.0, age)` :215); no drift.
- p5:239 — claim (probe_workbench_exists returns True/False, or None if unknown) is true of the code (:255–259); no drift.
- p5:247 — claim (probe_workbench_exists returns None on a transport error) is true of the code (:253–254); no drift.
- p5:271 — claim (names absent from probes were never reached and are reported as such) is true of the code (`Probe(name, "not checked", "")` :277); no drift.
- p5:356 (3 rows on this docstring line) — claims (collect runs every probe in order, stopping at the first failure / runs probes in the order network, arcticbase, heartbeat, project / stops at the first failure) are true of the code (the ordered try/except blocks :361–388; PROBE_ORDER :46); no drift. (Citation artifact on the first row: evidence_line 361 points at `try:` while the cited text sits at :362 — the single known off-by-one evidence cite for this pass in notes.md Inventory quality; the lead is sound.)
- p5:399 — claim (the page carries a permanently-moving element so "the screen is alive" is answerable from three feet) is true of the code (the tick element :445–450; `setInterval(paintTick, 1000)` :526); no drift.
- p5:403 — claim (the tick is unaffected by the Pi having no RTC) is true of the code (`performance.now()` :448); no drift.
- p5:459 — claim (the screen says WHY there is no handoff offered) is true of the code (the `handoff_blocked` suffix :462–464); no drift.
- p5:465 — claim (handoff is manual, not automatic) is true of the code (the button + `wb.onclick` :472–474, not a redirect); no drift.
- p5:496 — claim (shutdown requires arm, then confirm) is true of the code (:506–511); no drift.
- p5:499 — claim (the armed state reverts on its own so a stray tap leaves nothing latched) is true of the code (`armTimer = setTimeout(disarm, 5000)` :509); no drift.
- p5:534 — claim (POWEROFF_CMD is routed through logind rather than calling /sbin/poweroff directly) is true of the code (`("systemctl", "poweroff")` :533; the lambda :567–568); no drift.
- p5:543 — claim (_origin_is_same_site rejects a cross-origin POST) is true of the code (the `origin == ALLOWED_ORIGIN` check :560, enforced at :597); no drift.
- p5:545 — claim (the server binds to loopback by default) is true of the code (`--bind` default "127.0.0.1" :639); no drift.
- p5:554 — "A browser attaches Origin to any cross-origin POST" is a browser/HTTP-spec behavior claim; cannot_tell_from_this_file. The code's check (`origin == ALLOWED_ORIGIN` :560) is consistent with it; no drift evidence.
- p5:556 — claim (a missing Origin is accepted) is true of the code (`return origin is None or origin == ALLOWED_ORIGIN` :560); no drift.
- p5:557 — "A same-origin fetch from this page may omit Origin" is a browser-spec behavior claim; cannot_tell_from_this_file; no drift evidence.
- p5:558 — "curl-from-the-Pi is the operator" is a design-intent claim; cannot_tell_from_this_file. Cross-file note (synthesis): the status server and the kiosk both run as `pare` (bench/systemd/pare-bench-kiosk.service:37 `User=pare`), so a curling operator holds the same rights as the service; no finding.
- p5:577 — "ArcticBase serves index.html with no Cache-Control" is a cross-project claim (ArcticBase is not in this repo); cannot_tell_from_this_file. Corroborated in-repo by the comment itself (:577–578) and by the kiosk unit comment (bench/systemd/pare-bench-kiosk.service:62–64, citing §8.3); no drift evidence.
- p5:578 — "the kiosk runs --incognito" is a cross-file configuration claim; cannot_tell_from_this_file. Corroborated by the kiosk unit's `--incognito` flag (bench/systemd/pare-bench-kiosk.service:67); no drift evidence.
- p5:579 — claim (the status server sends Cache-Control: no-store) is true of the code (`self.send_header("Cache-Control", "no-store")` :579); no drift.
- p5:620 — claim (log_message is overridden to keep the journal readable) is true of the code (the no-op override :620–621); no drift.

## Notes

- 68 leads total (p1:8, p2:17, p4:9, p5:34; p3 = `{"none": true}` — zero
  p3 leads). One finding (F1, filed as Q2 in findings.md); 66 ruled out.
- p5 verdicts measured over the kept jsonl (canonical): consistent=29,
  cannot_tell=5 (source lines 554, 557, 558, 577, 578), contradicted=0.
  The subagent's RETURN reported 26 consistent — summing to 31, not 34 —
  the 8th recorded RETURN miscount (standing count rule: mechanical
  measurement over the input jsonl is canonical). Its "Ruled out: 65" is
  also internally inconsistent with its own adjudication — 66 is correct
  once F2/F3 are demoted.
- Corrections to the subagent's RETURN (recorded per the template):
  1. Mechanism: the RETURN said the server "sends a generic 500" on
     escape. It sends NO response at all (see F1) — the connection is
     closed unanswered, and the kiosk's catch paints the
     local-service-down banner. The consequence is worse than a 500: a
     500 would at least have been an answer.
  2. Region: the RETURN named only the :186 fetch; the unguarded region
     is :180–:191 (both bodies' parses included — a malformed /objects
     list or content payload raises just as surely as a transport
     failure).
  3. The RETURN's F2 ("p1's on_expiry claims are misleading") and F3
     ("p4's failure_handled_here misattributes handling") are
     meta-observations about the inventory pass's labels, not code
     defects — demoted here, judged on the quote not the label. The
     underlying leads are ruled out above. The one genuine mislabel,
     p4:186's `failure_handled_here: "yes"` (the fetch is handled
     nowhere — that IS the finding), is absorbed into F1.
- Rejects artifact (recorded per the template, not a verification gap):
  `p5_claims__bench_status_server.rejects.jsonl` holds 9 rows, all
  quote_mismatch (the known multi-line-docstring-quote artifact class).
  The row at source line 16 (claim "There are five probe candidates.",
  verdict "contradicted" against the 4-element PROBE_ORDER :46) is a
  FALSE within-file-boundary contradiction, RESOLVED: spec §10
  (docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md:487–
  490) — "When something does not arrive there are five candidates:
  tailnet, ArcticBase, daemon, worker, drive" — five diagnostic
  categories, not five probes. Not to be adjudicated as a lead; the
  other 8 rows are the same artifact class, likewise not lost leads. The
  p1/p2/p3/p4 rejects files are empty (0 rows).
- PROBE_TIMEOUT = 3.0 (:57, rationale comment :56) is a design note; not
  re-filed.
- This file is pure-stdlib synchronous Python that runs on the Pi (not
  this host) — live-process checks are N/A. The escape path was verified
  against the installed stdlib at /usr/lib/python3.12
  (http/server.py:395–430; socketserver.py:372–383 and :685–696;
  urllib/request.py:1342–1351).
- Synthesis spot-checks (own ranged reads, all rulings hold — no flips):
  probe_network :80–109 + probe_arcticbase :126–161 + probe_heartbeat
  :164–216 + probe_workbench_exists :238–259; http_fetch :346–351 +
  collect :354–394; _origin_is_same_site :542–560 + do_GET/do_POST/
  _fail/log_message :583–621 + main :626–648; kiosk JS :443–529;
  PROBE_ORDER :46 and PROBE_TIMEOUT :56–57; tests/test_bench_status.py
  :116–155; bench/systemd/pare-bench-kiosk.service (all 80 lines);
  spec §10 :487–490; all five input jsonls + the p5 rejects file.
