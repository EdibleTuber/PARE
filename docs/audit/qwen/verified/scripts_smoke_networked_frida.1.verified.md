# Verified: scripts_smoke_networked_frida p1+p2+p3+p4+p5 (task 1/1)

## F1 [Q][Low] Broad `except Exception:` swallows error details in polling loop

Line 134 catches all exceptions in the 20-sample poll loop but only increments `errors` without logging the exception. The loop (lines 131-135) calls `pool.call_tool("frida", "list_sessions", {})` inside `try/except Exception:`, and the handler does nothing but `errors += 1`. The errors counter IS used at line 151 (`failures += not ok("polling works at all", False, f"{errors} errors")`), so failures are reported - but the specific exception type, message, and traceback are lost, making debugging opaque when the polling loop encounters repeated failures.

Leads: p2-A:134, p4:132

## Ruled out

p1:53, p1:63 - config values passed to constructors (WorkerSpec, WorkerManager), not blocking waits.
p1:167 - intentional interactive prompt requiring human input; no timeout by design.
p2-A:168 - proper handler for interactive prompt termination (EOFError/KeyboardInterrupt).
p3:22,26,27,64,73,84,85,95,113,116,133,135,142,147,151,155,157,158,179,181,183 - all single-threaded state writes in main(), no concurrent access, no awaits between read and write.
p4:52 - mislabeled: local object construction (WorkerSpec dataclass), not HTTP.
p4:58 - standard library tempfile.mkdtemp(), crash on failure acceptable for smoke test.
p4:61 - mislabeled: constructor argument passing (ToolApprovalRegistry, AuditLog), not file_write.
p4:71 - failure checked and handled (lines 74-78: returns 1 with diagnostic).
p4:91,102,155,178,188 - smoke test design expects loud failure on network errors; no silent swallowing.
p4:132 - in polling loop with exception tracking (see p2-A:134 / F1).
p4:167 - guarded by try/except for EOFError/KeyboardInterrupt (lines 168-171).
p5:5,6,123,142,147 - consistent with code.
p5:86,105,108,125,191 - cannot tell from this file alone (worker behavior, frida pseudo-device names, measurement baselines, remote process state).

## Notes

- **p5 verdicts seen:** consistent=5, cannot_tell=5, contradicted=0.
- **Rejects disposition:** p1/p2/p3 rejects are 0 bytes (empty). p4 rejects = 99 fragments = 11 exact duplicates of kept p4 leads (src lines 52/58/61/71/91/102/132/155/167/178/188). p5 rejects = 126 fragments = 10 exact duplicates of kept p5 leads + 4 quote-gate failures (multi-line spans at :6-7 docstring, :104-106 comment variants, :190-191 print variant). All 4 quote-gate failures sit in regions already covered by kept leads (p5:5/6, p5:105, p5:191).
- **Mislabeled leads:** p4:52 labeled "http" but is WorkerSpec() constructor (zero I/O). p4:61 labeled "file_write" but is constructor argument passing.
- **No create_task in file** - entire script runs as a single linear async task (confirmed by absence of create_task), so all p3 state writes are single-threaded.
- **Context file verified:** 1652 lines, confirms no prior confirmed findings for this file.
