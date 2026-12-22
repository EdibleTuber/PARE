# ADVERSARIAL REVIEW: /snapshot's table renderer and capture viewer, just fixed

Repo: /mnt/secondary/projects/PARE. Read the real files; do not reason from
this brief alone.

## What changed, and the two invariants

Q4 -- `pare/commands/snapshot.py` `_render`. The capture layer stores
NON-JSON bodies on purpose (`agent_core/capture/layer.py`: `text =
stringify_result(result)`, then its own `try: json.loads(text) except
(ValueError, TypeError, RecursionError): value = text`, then `body=text`).
An unguarded `json.loads` here raised `JSONDecodeError` for that whole
class.
INVARIANT: `/snapshot` renders ANY stored body without raising, and SHOWS
the stored content -- a body that is not JSON must appear, not merely fail
to crash.

Q6 -- `pare/commands/_snapshot_render.py` `render_table`. `cols` came from
`rows[0].keys()`, so a key absent from the FIRST row was silently dropped.
INVARIANT: every key present in ANY row gets a column; column order is
first-appearance and therefore deterministic; a row missing a column
renders blank and stays aligned.

## YOUR JOB -- THIS IS DIFFERENT FROM THE USUAL REQUEST

You are given the TESTS as well as the fix. Attack the TESTS' ORACLES, not
their coverage. Specifically:

1. Write a WRONG implementation of `render_table` or `_render` that still
   passes every test below. A fix that satisfies the tests while violating
   an invariant above is the finding I most want. Give the code.
2. Find an assertion that is VACUOUS -- true regardless of the production
   code, or true because of how the test sets itself up rather than because
   of what it exercises.
3. Find an input satisfying the invariants' premises that the fix handles
   WRONGLY and no test reaches. Name the input concretely.

Do NOT report "there is no test for X" as a finding on its own. A coverage
gap matters here only if you also name the concrete input that breaks the
fix. That is the difference between the two.

## Specific things worth your attention

- `dict.fromkeys(key for row in rows for key in row)`: does this hold
  first-appearance order for every input shape? What if a row is not a
  dict, or has non-string keys, or is empty?
- `render_table`'s width logic was written assuming `cols` came from one
  row. Read `widths`, the shrink loop at `while line_len() > max_width`,
  and `fmt`. With a UNION of keys, `cols` can now be much longer than any
  single row's key count. Can the shrink loop fail to terminate, divide by
  zero, or produce a negative width? What does `len(cols) - 1` do when
  `cols` is empty but `rows` is not?
- `max(len(c), *(len(v) for v in cell[c]))`: what happens when `rows` has
  exactly one element? When a cell list is empty?
- Q4's guard catches `(ValueError, TypeError, RecursionError)`. Is there an
  input where `json.loads` raises something else, or where it SUCCEEDS and
  returns something `infer_rows` then mishandles?
- `_render` does `row["body"]`. What if the key is absent or the value is
  `None` or `bytes`?

## Rules

- Cite path:line you actually read. Name concrete inputs.
- No verdict labels; I re-adjudicate every claim against the repo myself.
- If you cannot break it, list what you tried and why each failed.
- Do not ask for, read or reference any credential, token or env file.
  There are none you need and none will be provided.

## Production diff

```diff
diff --git a/pare/commands/_snapshot_render.py b/pare/commands/_snapshot_render.py
index c61ebf1..16938ae 100644
--- a/pare/commands/_snapshot_render.py
+++ b/pare/commands/_snapshot_render.py
@@ -14,7 +14,18 @@ def _clip(value: str, width: int) -> str:
 def render_table(rows: list[dict], max_width: int = 100) -> str:
     if not rows:
         return "(no rows)"
-    cols = list(rows[0].keys())
+    # EVERY row's keys, not just the first row's. Taking `rows[0].keys()`
+    # dropped any key absent from the first row with no error and no marker,
+    # and the omission is SILENT -- the operator sees a complete-looking
+    # table. It is also influenceable: the party supplying the rows chooses
+    # their order, so it could decide which columns exist by controlling
+    # which row lands first.
+    #
+    # `dict.fromkeys` is what makes this deterministic, which this module's
+    # docstring promises: it keeps first-appearance order, where a set would
+    # not. `cell` below already reads `r.get(c, "")`, so a row missing a
+    # column renders blank and stays aligned.
+    cols = list(dict.fromkeys(key for row in rows for key in row))
     cell = {c: [str(r.get(c, "")) for r in rows] for c in cols}
     # Natural width per column, then shrink the widest until the line fits.
     widths = {c: max(len(c), *(len(v) for v in cell[c])) for c in cols}
diff --git a/pare/commands/snapshot.py b/pare/commands/snapshot.py
index fd859f3..b4e1e36 100644
--- a/pare/commands/snapshot.py
+++ b/pare/commands/snapshot.py
@@ -61,7 +61,23 @@ class Snapshot(Command):
     def _render(self, row: dict | None, query: str = "") -> str:
         if row is None:
             return "capture read failed"
-        rows = infer_rows(json.loads(row["body"]))
+        # The capture layer DELIBERATELY stores non-JSON bodies: it sets
+        # `text = stringify_result(result)`, which concatenates the MCP
+        # result's text blocks and does not produce JSON, and stores that raw
+        # text after its own parse fails. Error results are stored and never
+        # stubbed, and those are plain text, so an unguarded `json.loads`
+        # here raised JSONDecodeError for a routine class of capture.
+        #
+        # This is layer.py's own guard, mirrored deliberately rather than
+        # reinvented, including its exception tuple: TypeError and
+        # RecursionError are there because `json.loads` raises them for a
+        # non-str body and for pathological nesting respectively, neither of
+        # which is a ValueError.
+        try:
+            value = json.loads(row["body"])
+        except (ValueError, TypeError, RecursionError):
+            value = row["body"]  # opaque blob / error text -> degenerate row
+        rows = infer_rows(value)
         if query:
             q = query.lower()
             rows = [r for r in rows if any(q in str(v).lower() for v in r.values())]
```

## Test diff (attack these oracles)

```diff
diff --git a/tests/test_snapshot_command.py b/tests/test_snapshot_command.py
index 3521472..8f10e0a 100644
--- a/tests/test_snapshot_command.py
+++ b/tests/test_snapshot_command.py
@@ -69,3 +69,50 @@ async def test_snapshot_renders_real_frida_envelope_as_rows():
     assert "init" in text and "zygote" in text
     assert "pid" in text                 # process columns, not envelope keys
     assert "summary" not in text.split("\n")[0]  # header is not the envelope
+
+
+@pytest.mark.asyncio
+async def test_snapshot_renders_a_capture_whose_body_is_not_json():
+    """Q4 regression. The capture layer DELIBERATELY STORES NON-JSON BODIES:
+    `agent_core/capture/layer.py` does `text = stringify_result(result)`,
+    which concatenates the MCP result's text blocks and does not produce
+    JSON, then wraps its own parse in
+    `except (ValueError, TypeError, RecursionError): value = text` and
+    stores `body=text` -- the RAW text. Error results are stored and never
+    stubbed, and those are plain text, so this is a routine class of
+    capture, not an edge case.
+
+    `/snapshot <ref>` on one of them raised `JSONDecodeError`. The daemon
+    catches it, so the operator saw `"JSONDecodeError: ..."` instead of the
+    capture -- no crash and no data loss, the body being intact in the
+    store, but the viewer whose stated purpose is a "complete,
+    deterministic" view failed for exactly the class the storage layer went
+    out of its way to support.
+
+    Driven through the public `run()` rather than `_render` directly: the
+    defect is reached by an ordinary operator action, and `run()` is where
+    the body comes back out of a real store.
+    """
+    s = CaptureStore.open_memory()
+    await s.write(CaptureRecord(
+        worker="frida", tool="frida_list", session_id=None, launch_ts=1.0,
+        summary="error", body="ERROR: device not found", rows=1, addrs=[]))
+
+    out = await _collect(Snapshot().run("", _Ctx(_Agent(s))))
+    text = out[0].text
+
+    assert "JSONDecodeError" not in text, (
+        f"the viewer still reports a parse failure: {text!r}")
+    assert "device not found" in text, (
+        "the stored text must be SHOWN, not merely not-crashed-on: "
+        f"{text!r}")
+
+
+@pytest.mark.asyncio
+async def test_a_non_json_body_is_not_mistaken_for_a_json_one():
+    """The other side of Q4, so the fix cannot be "treat everything as
+    text". A JSON body must still be unwrapped into columns."""
+    out = await _collect(Snapshot().run("", _Ctx(_Agent(await _store()))))
+    text = out[0].text
+    assert "pid" in text and "zygote" in text
+    assert "· 2 rows" in text
diff --git a/tests/test_snapshot_render.py b/tests/test_snapshot_render.py
index 90babfa..afadedb 100644
--- a/tests/test_snapshot_render.py
+++ b/tests/test_snapshot_render.py
@@ -23,3 +23,61 @@ def test_render_catalog_lists_sources_and_counts():
     out = render_catalog([{"source": "enumerate_applications:device=emu", "count": 21}])
     assert "enumerate_applications:device=emu" in out
     assert "21" in out
+
+
+def test_a_column_present_only_in_a_later_row_is_still_rendered():
+    """Q6 regression. The column set came from `rows[0].keys()` only and was
+    never revisited, so a key absent from the FIRST row was dropped with no
+    error and no marker -- a SILENT omission, which is why it rates above
+    its apparent size: the operator cannot tell a column is missing.
+
+    The reachability argument is what escalated it Low -> Medium: the party
+    supplying the rows ALSO CHOOSES THEIR ORDER, so it can decide which
+    columns exist by controlling which row lands first. A target app that
+    enumerates first without the revealing key suppresses that column for
+    every later row, and the operator sees a complete-looking table.
+    """
+    from pare.commands._snapshot_render import render_table
+
+    out = render_table([
+        {"pid": 1, "name": "a"},
+        {"pid": 2, "name": "b", "identifier": "com.evil.app"},
+    ])
+
+    assert "identifier" in out, f"the column header is missing:\n{out}"
+    assert "com.evil.app" in out, f"the value is missing:\n{out}"
+
+
+def test_the_column_order_follows_first_appearance():
+    """Pins the ORDER as a property rather than leaving it to dict
+    iteration: columns appear in the order they are first seen, so a stable
+    row set renders a stable table (the module's whole premise is
+    "deterministic ... rendering"). Asserted by relative position, not by a
+    literal header line, so adding a column does not break it."""
+    from pare.commands._snapshot_render import render_table
+
+    out = render_table([
+        {"pid": 1, "name": "a"},
+        {"pid": 2, "zzz": "z", "name": "b"},
+        {"pid": 3, "aaa": "x"},
+    ])
+    header = out.split("\n")[0]
+    positions = [header.index(c) for c in ("pid", "name", "zzz", "aaa")]
+    assert positions == sorted(positions), (
+        f"columns are not in first-appearance order: {header!r}")
+
+
+def test_a_ragged_row_leaves_its_missing_cell_blank():
+    """The keys are a union now, so most rows are missing most columns.
+    `cell` already used `r.get(c, "")`, and this pins that a row lacking a
+    column renders blank rather than raising or shifting its neighbours out
+    of alignment."""
+    from pare.commands._snapshot_render import render_table
+
+    out = render_table([{"a": "1"}, {"b": "2"}])
+    lines = out.split("\n")
+    header = lines[0]
+    assert "a" in header and "b" in header
+    # Both data rows exist and neither lost a cell to a KeyError.
+    assert len(lines) == 4, f"expected header, rule, 2 rows; got:\n{out}"
+    assert "1" in out and "2" in out
```

## Also read

- `pare/commands/_snapshot_render.py` (whole file, 48 lines)
- `pare/commands/snapshot.py` (whole file)
- `infer_rows` in the installed `agent_core` -- find it and read it; the
  invariants above depend on what it does with a bare string.
