from pare.commands._snapshot_render import render_table, render_catalog


def test_render_table_dynamic_columns_and_header():
    rows = [{"identifier": "com.bank", "name": "Bank", "pid": 0},
            {"identifier": "com.maps", "name": "Maps", "pid": 11}]
    out = render_table(rows)
    assert "identifier" in out and "name" in out and "pid" in out
    assert "com.bank" in out and "com.maps" in out


def test_render_table_clips_to_width():
    rows = [{"name": "x" * 300}]
    out = render_table(rows, max_width=80)
    assert all(len(line) <= 80 for line in out.splitlines())


def test_render_table_empty():
    assert "no rows" in render_table([]).lower()


def test_render_catalog_lists_sources_and_counts():
    out = render_catalog([{"source": "enumerate_applications:device=emu", "count": 21}])
    assert "enumerate_applications:device=emu" in out
    assert "21" in out


def test_a_column_present_only_in_a_later_row_is_still_rendered():
    """Q6 regression. The column set came from `rows[0].keys()` only and was
    never revisited, so a key absent from the FIRST row was dropped with no
    error and no marker -- a SILENT omission, which is why it rates above
    its apparent size: the operator cannot tell a column is missing.

    The reachability argument is what escalated it Low -> Medium: the party
    supplying the rows ALSO CHOOSES THEIR ORDER, so it can decide which
    columns exist by controlling which row lands first. A target app that
    enumerates first without the revealing key suppresses that column for
    every later row, and the operator sees a complete-looking table.
    """
    from pare.commands._snapshot_render import render_table

    out = render_table([
        {"pid": 1, "name": "a"},
        {"pid": 2, "name": "b", "identifier": "com.evil.app"},
    ])

    assert "identifier" in out, f"the column header is missing:\n{out}"
    assert "com.evil.app" in out, f"the value is missing:\n{out}"


def test_the_column_order_follows_the_input_and_not_the_key_SET():
    """Pins the ORDER deterministically, by feeding the SAME KEY SET in two
    different first-appearance orders and requiring two different headers.

    WHY IT IS SHAPED THIS WAY. The obvious version of this test -- one row
    set, assert the columns come out in first-appearance order -- is a
    HASH-SEED-DEPENDENT ORACLE, and a reviewer caught it. A wrong
    implementation using `list({...})` has one iteration order per key set,
    arbitrary but fixed for a given PYTHONHASHSEED, and for some seeds that
    order happens to equal first-appearance order. MEASURED on the set-based
    mutant across six seeds: caught at five, SURVIVED at PYTHONHASHSEED=4.
    A test that catches the wrong implementation five times in six is not a
    test, it is a coin.

    This shape cannot coincide. A set's iteration order depends only on the
    keys, so any set-based implementation renders BOTH inputs below with the
    SAME column order and fails the inequality -- for every seed, with no
    probability involved.
    """
    from pare.commands._snapshot_render import render_table

    def header(rows):
        return render_table(rows).split("\n")[0].split()

    forward = header([{"alpha": 1}, {"beta": 2}, {"gamma": 3}])
    reverse = header([{"gamma": 3}, {"beta": 2}, {"alpha": 1}])

    assert forward == ["alpha", "beta", "gamma"], forward
    assert reverse == ["gamma", "beta", "alpha"], reverse
    assert forward != reverse, (
        "the same key set rendered in the same column order regardless of "
        "input order, so the column set is unordered (a set, not "
        "dict.fromkeys) and the module's determinism promise is broken")


def test_a_ragged_row_leaves_its_missing_cell_blank():
    """The keys are a union now, so most rows are missing most columns.
    `cell` already used `r.get(c, "")`, and this pins that a row lacking a
    column renders blank rather than raising or shifting its neighbours out
    of alignment."""
    from pare.commands._snapshot_render import render_table

    out = render_table([{"a": "1"}, {"b": "2"}])
    lines = out.split("\n")
    header = lines[0]
    assert "a" in header and "b" in header
    # Both data rows exist and neither lost a cell to a KeyError.
    assert len(lines) == 4, f"expected header, rule, 2 rows; got:\n{out}"
    assert "1" in out and "2" in out
