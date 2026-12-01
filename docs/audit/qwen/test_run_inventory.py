#!/usr/bin/env python3
"""Tests for the citation gate in run_inventory.check_object.

The gate sees whatever json.loads returned: dicts, but also bare strings,
lists, numbers, null and booleans when the model emits them (the p6a run
produced 39 bare-string "kept" rows through this hole). These tests pin the
intended behaviour for every shape:

- a non-dict JSON value is rejected as not_object — a kept row is always a
  dict — and the reject row must stay JSON-serializable for write()
- a dict without line/quote is a summary row (none-markers, per-key rollups)
- a dict whose line/quote/file carry an unusable type is a reject, not a
  crash: quote not a str -> bad_quote_type, file not a str/null ->
  bad_file_type — and the reject row must stay JSON-serializable for write()
- a dict whose quote sits on its cited source line is kept

Run: .venv/bin/python -m pytest docs/audit/qwen/test_run_inventory.py
"""
import json
from types import SimpleNamespace

from run_inventory import Incomplete, check_object, run_pass

SOURCES = {"a.py": ["def f():", "    x = 1", "    return x"]}
DEFAULT_FILE = "a.py"


def _assert_not_object_reject(value):
    kind, row = check_object(value, SOURCES, DEFAULT_FILE)
    assert kind == "reject"
    assert row["reason"] == "not_object"
    # the reject row is handed to write(), which json.dumps it
    assert json.loads(json.dumps(row))["raw"] == value


def test_bare_string_without_keywords_is_rejected_not_object():
    _assert_not_object_reject("just a sentence, no keywords")


def test_bare_list_is_rejected_not_object():
    # a list can nest objects; the raw value must survive the round-trip
    _assert_not_object_reject([{"line": 1, "quote": "def f()"}, 2])


def test_bare_string_containing_line_and_quote_is_rejected_not_object():
    # both keywords present as substrings: the unpatched gate crashes here
    _assert_not_object_reject('the words "line" and "quote" appear')


def test_bare_int_is_rejected_not_object():
    _assert_not_object_reject(42)


def test_bare_null_is_rejected_not_object():
    _assert_not_object_reject(None)


def test_bare_true_is_rejected_not_object():
    _assert_not_object_reject(True)


def test_dict_with_matching_line_and_quote_is_kept():
    kind, row = check_object({"line": 2, "quote": "x = 1"},
                             SOURCES, DEFAULT_FILE)
    assert kind == "keep"
    assert row["line"] == 2
    assert row["quote"] == "x = 1"


def test_dict_without_line_or_quote_is_summary():
    kind, row = check_object({"none": True}, SOURCES, DEFAULT_FILE)
    assert kind == "summary"
    assert row == {"none": True}


# --- bad field types: reject, never crash ------------------------------------
#
# check_object must be total: it returns for every value json.loads can
# produce and never raises. A dict whose quote/file has an unusable type is a
# reject (a model that emits a key with no value emits {"quote": null}, and
# run_pass catches only Incomplete, so one such row would otherwise abort the
# whole remaining run). The reject reasons stay distinct from quote_mismatch
# and not_object so the .rejects.jsonl files remain classifiable.

def _assert_bad_field_type_reject(obj, expected_reason):
    kind, row = check_object(obj, SOURCES, DEFAULT_FILE)
    assert kind == "reject"
    assert row["reason"] == expected_reason
    assert row["reason"] not in ("quote_mismatch", "not_object")
    # the reject row is handed to write(), which json.dumps it: it must stay
    # serializable for every input shape (round-1 invariant)
    assert json.loads(json.dumps(row)) == row


def test_dict_with_int_quote_is_rejected_bad_quote_type():
    _assert_bad_field_type_reject({"line": 1, "quote": 42}, "bad_quote_type")


def test_dict_with_null_quote_is_rejected_bad_quote_type():
    _assert_bad_field_type_reject({"line": 1, "quote": None}, "bad_quote_type")


def test_dict_with_list_file_is_rejected_bad_file_type():
    _assert_bad_field_type_reject({"line": 1, "quote": "x", "file": ["a.py"]},
                                  "bad_file_type")


# --- run_pass: prior output must survive a failed run ------------------------
#
# run_inventory.run() used to unlink {name}.* BEFORE calling ask(), so a cap
# failure, a crash, or a dropped connection destroyed a previously-good
# .jsonl/.rejects.jsonl pair. run_pass() takes the ask function as a parameter
# so these invariants are testable without a live model:
#   I1 — a run that reaches write() leaves exactly the new .jsonl +
#        .rejects.jsonl for that name and no stale .FAILED
#   I2 — a run that raises Incomplete leaves a fresh .FAILED and keeps any
#        previously-good .jsonl/.rejects.jsonl for that name
#   I3 — the {name}.* cleanup glob cannot reach another pass's files (the dot
#        after the name is the boundary; no pass name is a prefix of another)

ARGS = SimpleNamespace(url="http://127.0.0.1:1", model="test-model",
                       max_tokens=100, think=False)
GOOD_TEXT = '{"line": 1, "quote": "def f()"}\n{"none": true}\n'


def _ok_ask(url, model, token, prompt, max_tokens, think):
    return GOOD_TEXT


def _incomplete_ask(url, model, token, prompt, max_tokens, think):
    raise Incomplete("finish_reason='length', content_chars=999")


def test_i1_successful_run_leaves_only_new_outputs_and_no_failed(tmp_path):
    (tmp_path / "p.jsonl").write_text('{"stale": true}\n')
    (tmp_path / "p.rejects.jsonl").write_text('{"reason": "old", "line": 9}\n')
    (tmp_path / "p.FAILED").write_text("an old failure\n")
    failures = []
    run_pass("p", "prompt", SOURCES, DEFAULT_FILE, out_dir=tmp_path, args=ARGS,
             token=None, failures=failures, ask_fn=_ok_ask)
    assert failures == []
    rows = [json.loads(l) for l in (tmp_path / "p.jsonl").read_text().splitlines()
            if l.strip()]
    assert rows == [{"line": 1, "quote": "def f()", "file": "a.py"},
                    {"none": True}]  # the new rows, not the stale one
    assert (tmp_path / "p.rejects.jsonl").is_file()  # rewritten (0 rejects here)
    assert not (tmp_path / "p.FAILED").exists()  # I1: no stale .FAILED


def test_i2_incomplete_run_keeps_prior_outputs_and_writes_failed(tmp_path):
    prior_good = '{"line": 1, "quote": "def f()"}\n'
    prior_rej = '{"reason": "quote_mismatch", "line": 9}\n'
    (tmp_path / "p.jsonl").write_text(prior_good)
    (tmp_path / "p.rejects.jsonl").write_text(prior_rej)
    failures = []
    run_pass("p", "prompt", SOURCES, DEFAULT_FILE, out_dir=tmp_path, args=ARGS,
             token=None, failures=failures, ask_fn=_incomplete_ask)
    assert failures == ["p"]
    assert (tmp_path / "p.FAILED").read_text() == \
        "finish_reason='length', content_chars=999\n"
    assert (tmp_path / "p.jsonl").read_text() == prior_good  # prior kept
    assert (tmp_path / "p.rejects.jsonl").read_text() == prior_rej


def test_i2_incomplete_run_rewrites_a_stale_failed(tmp_path):
    (tmp_path / "p.FAILED").write_text("an old failure\n")
    failures = []
    run_pass("p", "prompt", SOURCES, DEFAULT_FILE, out_dir=tmp_path, args=ARGS,
             token=None, failures=failures, ask_fn=_incomplete_ask)
    assert (tmp_path / "p.FAILED").read_text() == \
        "finish_reason='length', content_chars=999\n"  # fresh, not the old one


def test_i3_cleanup_glob_does_not_reach_other_passes(tmp_path):
    # a sibling pass whose name extends ours: the dot in {name}.* is the
    # boundary, so p.* must not touch p_extra.*
    (tmp_path / "p.jsonl").write_text('{"stale": true}\n')
    (tmp_path / "p_extra.jsonl").write_text('{"other": true}\n')
    (tmp_path / "p_extra.rejects.jsonl").write_text("")
    failures = []
    run_pass("p", "prompt", SOURCES, DEFAULT_FILE, out_dir=tmp_path, args=ARGS,
             token=None, failures=failures, ask_fn=_ok_ask)
    assert "stale" not in (tmp_path / "p.jsonl").read_text()
    assert (tmp_path / "p_extra.jsonl").read_text() == '{"other": true}\n'
    assert (tmp_path / "p_extra.rejects.jsonl").is_file()
