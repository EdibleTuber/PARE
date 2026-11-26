# REUSABLE — a correct cross-repo literal is not a finding, it is fix scope


Step 6a's Q-A asked for a judgment: is a currently-CORRECT value literal that mirrors a
dependency's constant worth filing, given the rule to prefer fixes that stop the clock?
The reviewer filed it (F-A1, three instances of `512` plus one `64 KiB`).

Synthesis ruled: **no.** All four are correct — `agent_core/capture/stub.py:14`
`max_bytes: int = 512`, never overridden by its only caller
(`agent_core/capture/layer.py:71`), and `agent_core/capture/store.py:56`
`blob_threshold: int = 65536` = 64 KiB, which is what PARE gets because
`pare/capture_store.py:64` uses `CaptureStore.open(db_path)`. (Synthesis specifically
checked whether PARE might instead take the `blob_threshold=1 << 30` path at
`store.py:106`; that is `open_memory()`, which PARE does not use for real stores, so
the doc's 64 KiB is right.)

Filing a correct value as a finding would make the register assert a defect where none
exists, and by that logic every accurate cross-repo literal in the repo is a finding.
The legitimate content is a RECOMMENDATION, and it belongs to the W-class fix batch:
when W1–W10 and D3 are fixed by removing rotting-prone literals, these four should go
in the same edit, since they are in the same files and the same shape. Recorded as fix
scope, not as a finding.
