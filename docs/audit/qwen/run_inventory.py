#!/usr/bin/env python3
"""Run the audit inventory passes against a local model and verify citations.

Adapted from the PAL audit (its docs/audit/qwen/run_inventory.py).
Differences for PARE:
- per-file passes run over `pare/`, `bench/` and `scripts/` (Python only;
  the shell deploy/doctor scripts are covered by hand in the S/drift
  synthesis phase); stub files with fewer than 10 lines are skipped
- output names use the slash-escaped path relative to the repo root
  (pare/agent.py -> p1__pare_agent); bench/ and scripts/ names never
  collide with pare/ stems
- requests are authenticated with the manager token (the manager has required
  it since the inference-server phase-6 shared-token work); the token file
  defaults to ~/.config/llama/manager-token
- the p6 config surface: pare/config.py, workers.yaml (the trust anchor),
  .env.example, agent_core's config module (from the repo venv), the repo
  deploy/ files, the bench units, and the installed user unit WITH its
  host-only manager-token drop-in, so repo-vs-host drift is visible.
  The live daemon's /proc/<pid>/environ is deliberately NOT in the surface:
  it is a NUL-separated blob, and the drift check against it is done by
  hand at synthesis time.

Requests go one at a time with stream=true, so they never hit the manager's
120s non-streaming timeout (incident 2026-10-27, F4).

Every entry whose `quote` is not on its cited line is moved to *.rejects.jsonl.
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PROMPTS = HERE / "prompts"

PER_FILE_PASSES = ["p1_timeouts_waits", "p2_exceptions_tasks", "p3_state_writes",
                   "p4_external_effects", "p5_claims"]


def code_files() -> list[Path]:
    files = []
    for pkg in ("pare", "bench", "scripts"):
        files += sorted((REPO / pkg).rglob("*.py"))
    return sorted(p for p in files
                  if len(p.read_text(errors="replace").splitlines()) >= 10)


def agent_core_config() -> Path | None:
    hits = sorted((REPO / ".venv").glob("lib/python*/site-packages/agent_core/config.py"))
    return hits[0] if hits else None


def config_files() -> list[Path]:
    files = [
        REPO / "pare/config.py",
        REPO / "workers.yaml",
        REPO / ".env.example",
    ]
    ac = agent_core_config()
    if ac:
        files.append(ac)
    files += sorted((REPO / "deploy").rglob("*"))
    files += sorted((REPO / "bench/systemd").glob("*.service"))
    user_unit = Path.home() / ".config/systemd/user/pare-daemon.service"
    if user_unit.is_file():
        files.append(user_unit)
        files += sorted((user_unit.parent / "pare-daemon.service.d").glob("*.conf"))
    return [f for f in files if f.is_file()]


def numbered(path: Path) -> list[str]:
    return path.read_text(errors="replace").splitlines()


def render(path: Path, lines: list[str]) -> str:
    return f"===== FILE: {path} =====\n" + "\n".join(
        f"{i:04d}| {line}" for i, line in enumerate(lines, 1))


class Incomplete(Exception):
    pass


def ask(url: str, model: str, token: str | None, prompt: str, max_tokens: int, think: bool) -> str:
    body = json.dumps({
        "model": model, "stream": True, "temperature": 0.3, "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
        "chat_template_kwargs": {"enable_thinking": think},
    }).encode()
    headers = {"content-type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{url}/v1/chat/completions", data=body, headers=headers)
    out, finish = [], None
    with urllib.request.urlopen(req, timeout=900) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            choice = json.loads(line[5:])["choices"][0]
            finish = choice.get("finish_reason") or finish
            delta = choice.get("delta", {})
            if delta.get("content"):
                out.append(delta["content"])
                print(delta["content"], end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    text = "".join(out)
    # An empty or length-capped answer is a failed run, not an empty inventory.
    if finish != "stop" or not text.strip():
        raise Incomplete(f"finish_reason={finish!r}, content_chars={len(text)}")
    return text


def check_object(obj: object, sources: dict[str, list[str]], default_file: str | None):
    """Verify one parsed record against the cited source line.

    Returns (kind, obj) with kind in {"keep", "summary", "reject"}.

    Totality: this returns for every value json.loads can produce and never
    raises. A non-dict is rejected as not_object (a kept row is always a
    dict). A dict without line/quote is a summary row. A dict whose quote or
    file carries an unusable type is a reject, not a crash: quote not a str
    is bad_quote_type, file not a str (or null) is bad_file_type. A dict
    whose fields are well-typed but whose quote is not on its cited line is
    quote_mismatch, as is one whose line is a bool (bool subclasses int, so
    an unguarded isinstance check would accept True as line 1). The reject reasons — not_object, bad_quote_type,
    bad_file_type, quote_mismatch — are all distinct and classifiable in the
    .rejects.jsonl files (census.py groups by reason).

    Used by verify() and by recover_fragments.py / recover_p6.py so the
    recovered rows go through exactly the same gate as the live ones.
    """
    if not isinstance(obj, dict):
        return "reject", {"reason": "not_object", "raw": obj}
    if "line" not in obj or "quote" not in obj:
        return "summary", obj  # summary / none rows carry no citation
    fname = obj.get("file", default_file)
    q = obj["quote"]
    if not isinstance(q, str):
        return "reject", {"reason": "bad_quote_type", **obj}
    if not isinstance(fname, (str, type(None))):
        return "reject", {"reason": "bad_file_type", **obj}
    lines = sources.get(fname)
    n = obj["line"]
    # `isinstance(n, int)` alone accepts True/False, because bool subclasses
    # int: {"line": true} would then validate against lines[0] and be KEPT
    # with a bool citation. evcheck.py:62 already excludes bool; match it.
    ok = (lines is not None and isinstance(n, int) and not isinstance(n, bool)
          and 1 <= n <= len(lines)
          and q.strip() and q.strip() in lines[n - 1])
    if not ok:
        return "reject", {"reason": "quote_mismatch", **obj}
    if default_file:
        obj.setdefault("file", fname)
    return "keep", obj


def verify(text: str, sources: dict[str, list[str]], default_file: str | None):
    good, bad = [], []
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            # The model echoes the zero-padded line prefix ("line": 0025), which is invalid JSON.
            obj = json.loads(re.sub(r'(":\s*)0+(\d)', r"\1\2", raw))
        except json.JSONDecodeError:
            bad.append({"reason": "not_json", "raw": raw})
            continue
        kind, obj = check_object(obj, sources, default_file)
        (good if kind in ("keep", "summary") else bad).append(obj)
    return good, bad


def write(out_dir: Path, name: str, good, bad):
    for suffix, rows in ((".jsonl", good), (".rejects.jsonl", bad)):
        (out_dir / f"{name}{suffix}").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(f"{name}: {len(good)} kept, {len(bad)} rejected", flush=True)


def run_pass(name, prompt, sources, default_file, *, out_dir, args, token,
             failures, ask_fn=ask):
    """Run one pass and write its outputs.

    ask_fn is injectable so the failure ordering is testable without a live
    model (see test_run_inventory.py, invariants I1-I3). Prior outputs for
    `name` are only cleared AFTER ask() succeeds, so a cap failure, a crash,
    or a dropped connection can never destroy evidence a previous run kept.
    The {name}.* glob is name-bounded by the dot: no pass name is a prefix of
    another (checked against all 213 wave-1 names), so it cannot reach
    another pass's files.
    """
    try:
        text = ask_fn(args.url, args.model, token, prompt,
                      args.max_tokens, args.think)
    except Incomplete as exc:
        (out_dir / f"{name}.FAILED").write_text(str(exc) + "\n")  # keep prior outputs
        failures.append(name)
        print(f"{name}: FAILED ({exc})", flush=True)
        return
    for stale in out_dir.glob(f"{name}.*"):  # clear only after success
        stale.unlink()
    good, bad = verify(text, sources, default_file)
    write(out_dir, name, good, bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:11434")
    ap.add_argument("--model", default="Qwen3.6-35B-A3B-UD-IQ4_NL_XL")
    ap.add_argument("--token-file", default="~/.config/llama/manager-token")
    ap.add_argument("--passes", nargs="*", default=PER_FILE_PASSES + ["p6_config_surface"])
    ap.add_argument("--files", nargs="*",
                    help="limit per-file passes to these basenames")
    ap.add_argument("--p6-files", nargs="*",
                    help="explicit file list for p6_config_surface (default: derived config "
                         "surface). Use with --p6-name to run p6 in subsets when the full "
                         "surface exceeds the output cap.")
    ap.add_argument("--p6-name", default="p6_config_surface",
                    help="output basename for the p6 run (must differ between subset runs)")
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--think", action="store_true", help="enable model reasoning (default off)")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    token_path = Path(args.token_file).expanduser()
    token = token_path.read_text().strip() if token_path.is_file() else None
    common = (PROMPTS / "_common.md").read_text()
    failures = []

    def run(name, prompt, sources, default_file):
        run_pass(name, prompt, sources, default_file,
                 out_dir=out_dir, args=args, token=token, failures=failures)

    for p in args.passes:
        task = (PROMPTS / f"{p}.md").read_text()
        if p == "p6_config_surface":
            files = ([Path(x) for x in args.p6_files] if args.p6_files
                     else config_files())
            missing = [str(f) for f in files if not f.is_file()]
            if missing:
                print(f"p6: missing files, aborting: {missing}", flush=True)
                sys.exit(2)
            sources = {str(f): numbered(f) for f in files}
            prompt = common + "\n" + task + "\n\n" + "\n\n".join(
                render(f, sources[str(f)]) for f in files)
            run(args.p6_name, prompt, sources, None)
            continue
        for f in code_files():
            if args.files and f.name not in args.files:
                continue
            lines = numbered(f)
            prompt = common + "\n" + task + "\n\n" + render(f, lines)
            name = f"{p}__{f.relative_to(REPO).with_suffix('').as_posix().replace('/', '_')}"
            run(name, prompt, sources={str(f): lines}, default_file=str(f))

    if failures:
        print(f"\n{len(failures)} FAILED: {' '.join(failures)}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
