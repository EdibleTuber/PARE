# Verified: pare_arcticbase p1+p2A+p4+p5 (task 1/1)

_Persisted by synthesis after spot-checks — the subagent's write was
denied (8th denial); content is the subagent's returned report with
three Notes cites corrected (see Notes, last item)._

## Ruled out

p1:71 — constructor default parameter (5.0 s), not a live wait; enforced at :94, expiry caught at :99.
p1:94 / p4:3 — bounded socket timeout (default 5.0 s); expiry → URLError caught at :99 → Unreachable.
p1:99 / p2:2 / p4:5 — exception handler, not a timeout or wait (known p1 except-line mislabeled-timeout class).
p2:1 / p4:4 — intentional design: HTTPError returns (e.code, e.read()); the :97 comment "An HTTP error is an answer, not a failure to reach."
p4:1 — string-constant assignment; this file never reads os.environ (the URL arrives via the constructor argument) — p4 kind-mislabel instance #8.
p4:2 — Request object construction — zero I/O; the network effect is the urlopen at :94, guarded at :93–100.
p4:6 – p4:12 — all `_request` call sites (:105, :116, :120, :155, :163, :187, :195): the only network effect is the urlopen at :94, guarded at :93–100; HTTPError → (code, body) so each in-file caller's status check raises PublishFailed (health :106–107; ensure_workbench :126–127; publish :158–160/:166–169; upsert :188–190/:198–201); URLError/OSError → Unreachable; top-level callers catch ArcticBaseError/OSError (health.py:60–73, agent.py:910–914).
p5:1 — consistent: the two-call publish (POST metadata :155, PUT content :163) confirms the :39 claim — the workbench holds reports/descriptors; the bytes go to a separate endpoint.
p5:2–6 — consistent: all five subclasses (NotConfigured :49, Unreachable :53, PublishFailed :57, ContentTooLarge :61, UnpublishableKind :65) inherit ArcticBaseError :45.
p5:7 — consistent: _api raises NotConfigured when self._base is empty (:79–85); "Deliberately not defaulted to localhost" (:80) holds.
p5:8–11 — consistent: _check_publishable raises ContentTooLarge at :142 before any _request call (publish :151 precedes :155; upsert :186 precedes :187).
p5:12–13 — consistent: ensure_workbench returns True if it created it (:122–123), False if it existed (:117–118).
p5:14 — consistent: 409 handled at :124–125 → returns False ("A 409 counts as success" :113–114 holds).
p5:15–16 — consistent: both write paths go through _check_publishable (publish :151, upsert :186) — "neither can drift".
p5:17–19 — consistent: two HTTP calls (POST :155–157, PUT :163–165); returns oid at :170.
p5:20–21 — consistent: upsert creates via publish (:193–194) or replaces via PUT (:195–197).
p5:22–23 — consistent: upsert returns existing at :202 or publish returns oid at :170.
p5:24–25 — consistent: publish mints a new object per call (POST :155, id at :161).
p5:26–27 — consistent: upsert = publish for minting (:194) or replace for repeated writes (:195).
p5:28 — consistent: title matching at :191–192 (`o.get("title") == title`).
p5:29 — consistent: publish_report hardcodes kind="md" (:207); no parameter can change it.
p5:30 — consistent: publish_descriptor sends json.dumps(descriptor, indent=2, sort_keys=True) as kind="file" (:212–213).

## Notes

- W1 (filed, dispatch 19): the no-raise rstrip at :72 + the `_api` raise at :79–85 IS the mechanism of health.py:63's false "cannot happen" comment — judged as W1's mechanism here, not re-filed.
- p5 verdicts (measured mechanically over the kept jsonl, canonical): consistent=30, contradicted=0, cannot_tell=0. The subagent RETURN matched exactly — no miscount.
- p5 rejects (7 rows, all quote_mismatch) — multi-line docstring fragments, the known artifact class: module docstring at source :9 ×1, :15 ×1, :23 ×4; the publish_report docstring tail at :205 ×1. NOT lost leads: the no-executable family (:9/:15) is verified in code (the :131 allowlist + the hardcoded kinds :207 md / :212–213 file); the size family (:23 ×4) is covered by kept rows p5:8–11 + the pre-write check :138–145 (the server-side cap lines objects.py:151/:170–184/:313 are in the ArcticBase codebase — cannot_tell from this file); the :205 row is the same family as kept p5:29.
- Cross-pass dedup (one ruling, all labels cited): line 94 = p1:2 + p4:3; line 96 = p2:1 + p4:4; line 99 = p1:3 + p2:2 + p4:5.
- Repeated-source-line groups (adjudicated once): :46 ×5 (p5:2–6), :62 ×4 (p5:8–11), :111 ×2 (p5:12–13), :130 ×2 (p5:15–16), :150 ×3 (p5:17–19), :173 ×4 (p5:20–23), :176 ×2 (p5:24–25), :177 ×2 (p5:26–27).
- Kind mislabels: p1:3 (the :99 except handler labeled kind "timeout" — p1 except-line mislabeled-timeout class); p4:1 (the :42 string constant labeled env_read — p4 kind-mislabel instance #8).
- Quote check (synthesis, pre-dispatch, mechanical): 47/47 found, 0 mismatches (4 offset warnings on the repeated line `status, raw = self._request(` are matcher false-positives — the line genuinely repeats at :105/:120/:155/:163/:187/:195).
- Persistence: the subagent's write was denied (8th denial); synthesis re-adjudicated (full re-read of all 213 lines; 0 CONFIRMEDs to re-adjudicate; spot-checks p5:1, p5:2–6, p5:14, p5:28, p5:29–30, the p4:6–12 group, p2:1/p4:4, p4:1 — all hold; no flips) and corrected three Notes cites before persisting (rejects lines :23 ×4/:205, not :24/:205–206; repeated groups :150 ×3 and :173 ×4, not ×2).
