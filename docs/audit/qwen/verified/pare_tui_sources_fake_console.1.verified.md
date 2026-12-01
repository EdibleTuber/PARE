# Verified: pare_tui_sources_fake_console p3(17)+p5(5) (task 1/1)

(p1/p2/p4 for this file are `{"none": true}` (15 bytes each) — zero leads.
 Synthesis-persisted after re-adjudication: the subagent's write
 tool was DENIED — 21st denied write of the audit (21 denied vs
 4 non-denied) — and it returned the full report in RETURN; this
 file records that adjudication, re-verified by synthesis's own
 full re-read of the 108-line source (every in-file cite re-checked
 against the tree at HEAD d417ea4, code-identical to the cited
 base 050751e). No subagent ruling was flipped. The RETURN's
 "Ruled out: 17 leads" is a miscount — the report body actually
 covers all 22 leads (17 Ruled-out lines plus the 5 p5 claims,
 which the subagent parked in its Notes); the 5 p5 entries are
 moved into Ruled-out below per house style. 20th recorded
 RETURN miscount. established_context.md wc -l 3224 confirmed in
 the RETURN as the brief required. p5 raw tallies consistent=4
 contradicted=0 cannot_tell=1 match the RETURN and the kept jsonl
 exactly.)

## Ruled out

p3:33 — `self._session = session` is an `__init__` constructor assignment; single-threaded construction, no awaits
p3:34 — `self._buf = bytearray()` is an `__init__` constructor assignment
p3:35 — `self._oldest_retained = 0` is an `__init__` constructor assignment
p3:36 — `self._gaps: list[dict] = []` is an `__init__` constructor assignment
p3:37 — `self._alive = True` is an `__init__` constructor assignment
p3:38 — `self._fail_read: Exception | None = None` is an `__init__` constructor assignment
p3:39 — `self._fail_send: Exception | None = None` is an `__init__` constructor assignment
p3:40 — `self.sent: list[bytes] = []` is an `__init__` constructor assignment
p3:44 — `self._buf.extend(data)` in purely synchronous `feed`; no lock, no awaits between read and write
p3:52 — `self._oldest_retained = min(head, self._oldest_retained + n)` is a read-modify-write on one line in synchronous `drop`; no awaits between the read and the write
p3:56 — `self._gaps.append({...})` in purely synchronous `gap`; single append
p3:64 — `self._alive = False` in purely synchronous `die`
p3:67 — `self._fail_read = exc` in purely synchronous `fail_next_read`
p3:70 — `self._fail_send = exc` in purely synchronous `fail_next_send`
p3:81 — `exc, self._fail_send = self._fail_send, None` — one-shot flag read and cleared in a single tuple assignment in `send`; no awaits between the read and the clear
p3:83 — `self.sent.append(bytes(data))` — single append in `send`; no awaits
p3:87 — `exc, self._fail_read = self._fail_read, None` — one-shot flag read and cleared in a single tuple assignment in `read`; no awaits between the read and the clear
p5:19 — consistent, TRUE: `gap` builds exactly the documented dict shape (at_cursor/duration_s/reason/in_progress, :56–:61)
p5:20 — consistent, TRUE: :98 filters to gaps whose at_cursor falls in the read's byte window (the inclusive end next_cursor is the read's terminal cursor — the interval it traversed — matching the docstring)
p5:47 — consistent, TRUE: `drop` advances oldest_retained by n (:51–:52), evicting from the front of the buffer
p5:49 — consistent, TRUE: :52 clamps with min(head, ...) so oldest_retained can never run ahead of head
p5:50 — cannot_tell: rationale comment; the cross-file referent (`pare_hardware_mcp/ringbuffer.py:173-182`, cited in-tree at :12-13) is not in this tree; the :52 clamp implements the stated constraint; no contradiction

## Notes

- p3 ruling (whole family): this file is a purely synchronous in-memory double. All 17 p3 leads are event-loop-safe: the 8 `__init__` assignments (:33–:40) are construction-time only; feed/drop/gap/die/fail_next_read/fail_next_send (:43–:70) are plain sync methods; and the 4 `async def` bodies (attach/status/send/read, :73/:76/:79/:85) contain no awaits — grep await|asyncio|Lock|thread|Thread = 0 over the file. No await sits between any read and its dependent write, including the :52 read-modify-write and the :81/:87 one-shot flags (both read-and-cleared in a single line).
- p5 verdict tallies (RAW mechanical tallies over the kept jsonl): consistent=4, contradicted=0, cannot_tell=1 — matches the RETURN exactly.
- p5:20 nuance: the inclusive end of the :98 filter is `next_cursor`, the read's terminal cursor — the cursor interval the read traversed — so a gap recorded exactly at the terminal cursor is reported by that read. That matches the docstring's "falls inside the byte window that read just returned"; not a contradiction, no W finding.
- p5:50 cannot_tell stands as-is: the rationale ("there is nothing to evict that has not been written yet", :50) points at the real ring buffer, `pare_hardware_mcp/ringbuffer.py:173-182` (cited in-tree at :12-13; no lead cites :12-13 directly, so the in-tree cite itself carries no lead); that package is not in the PARE repo, not in the venv, and not in the ArcticBase checkout — genuinely unverifiable from this file. The :52 clamp (`min(head, ...)`) implements the stated constraint, so the in-repo comment is not falsified by a direct read; no W finding.
- Rejects: the p5 rejects file (7913 bytes / 108 `not_json` line-fragments) reassembles to 12 pretty-printed objects = the 5 kept leads (1:1 except `file`) plus 7 extras — six `dropped`-bullet sub-claims (rejects line attribution :16 ×3 and :17 ×3, over source docstring :15–:18: pure function of (cursor, oldest_retained); recomputed on every read; does not drain to zero after being reported; the counted bytes are excluded from data; they fell off the front of the ring buffer; they were never returned) + one class-docstring claim (line :30, the class docstring at :29–:30: read() reports the scripting conditions the way console_read would; its raw quote line carries an unescaped `"""`, the only object in the file that does not strictly re-parse). 11 consistent + 1 cannot_tell (the :50 rationale duplicate). Not a verification gap, no lost leads, no new leads; left untouched for the step-8 manual p5-rejects review (dispatch-32 precedent). p1/p2/p3/p4 rejects files 0 bytes.
- No previously adjudicated findings exist for fake_console.py in established_context.md (the app.py A3 blocks at :438/:2035 document it as the no-hardware fallback at app.py:460-463).
- established_context.md wc -l: 3224 (confirmed in the RETURN per the brief requirement).
