"""read_file: text files in the operator's project, and nothing else."""
import json
import os
from types import SimpleNamespace

import pytest

from pare.agent import PareAgent
from pare.tools.read_file import ReadFile


@pytest.fixture
def project(tmp_path, monkeypatch):
    home = tmp_path / "home"
    root = home / "Projects" / "cam"
    (root / ".pare").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    return root


async def read(cwd, path, window=262144, **args):
    ctx = SimpleNamespace(
        cwd=str(cwd) if cwd else None,
        agent=SimpleNamespace(config=SimpleNamespace(
            project_marker=".pare", context_window_tokens=window)))
    return json.loads(await ReadFile().run({"path": path, **args}, ctx))


def refused(result, *words):
    assert result["status"] == "error", result
    assert "content" not in result
    for word in words:
        assert word in result["reason"]


def numbered(n, prefix="line"):
    return "".join(f"{prefix} {i}\n" for i in range(1, n + 1))


# --- finding the file ------------------------------------------------------

async def test_reads_a_file_with_line_numbers(project):
    (project / "boot.log").write_text("U-Boot\nStarting kernel\n")
    out = await read(project, "boot.log")
    assert out["status"] == "ok"
    assert out["content"] == "1: U-Boot\n2: Starting kernel"
    assert out["lines"] == [1, 2] and out["total_lines"] == 2
    assert "next_line" not in out


async def test_accepts_home_full_and_relative_paths(project):
    (project / "logs").mkdir()
    (project / "logs" / "a.log").write_text("hit\n")
    for cwd, path in [
        (project, "~/Projects/cam/logs/a.log"),
        (project, str(project / "logs" / "a.log")),
        (project, "logs/a.log"),
        (project / "logs", "a.log"),
        (project / "logs", "../logs/a.log"),
    ]:
        assert (await read(cwd, path))["content"] == "1: hit", path


# --- staying inside the project --------------------------------------------

async def test_refuses_files_outside_the_project(project):
    secret = project.parent / "other.txt"
    secret.write_text("outside")
    (project / "link.txt").symlink_to(secret)
    for path in ["../other.txt", str(secret), "~/Projects/other.txt", "link.txt",
                 "/etc/hostname"]:
        refused(await read(project, path), "outside the project", str(project))


async def test_does_not_say_whether_an_outside_file_exists(project):
    (project.parent / "real.txt").write_text("x")
    real = await read(project, "../real.txt")
    fake = await read(project, "../fake.txt")
    assert real["reason"] == fake["reason"]


async def test_a_sibling_with_the_same_prefix_is_outside(project):
    sibling = project.parent / "cam-old"
    sibling.mkdir()
    (sibling / "a.txt").write_text("x")
    refused(await read(project, str(sibling / "a.txt")), "outside the project")


async def test_needs_a_project(project):
    (project.parent / "a.txt").write_text("x")
    refused(await read(project.parent, "a.txt"), "project folder", ".pare")
    refused(await read(None, "a.txt"), "project folder")


# --- secrets ---------------------------------------------------------------

@pytest.mark.parametrize("name", [
    ".env", ".env.local", "prod.env", "server.pem", "SERVER.KEY", "id_ed25519", "id_rsa",
    "id_rsa.bak", "id_ed25519_work", "server.pem.bak", ".env~", ".envrc", "putty.ppk",
    "release.jks", "debug.keystore", "cert.p12", ".netrc", ".git-credentials",
    ".ssh/config", ".git/config", ".aws/credentials", ".pare/project"])
async def test_refuses_likely_secrets(project, name):
    file = project / name
    file.parent.mkdir(exist_ok=True)
    file.write_text("hunter2")
    refused(await read(project, name), "secret" if ".pare" not in name else ".pare")


async def test_a_link_does_not_get_around_the_secret_check(project):
    (project / ".env").write_text("hunter2")
    (project / "notes.txt").symlink_to(project / ".env")
    refused(await read(project, "notes.txt"), "secret")


@pytest.mark.parametrize("name", [".env.example", "keyboard.txt", "environment.log", "id_rsa.pub"])
async def test_similar_names_are_not_secrets(project, name):
    (project / name).write_text("fine")
    assert (await read(project, name))["status"] == "ok"


async def test_a_linked_project_marker_is_still_private(project):
    (project / ".pare").rmdir()
    (project / "state").mkdir()
    (project / "state" / "capture.txt").write_text("x")
    (project / ".pare").symlink_to(project / "state")
    refused(await read(project, "state/capture.txt"), ".pare")


async def test_a_name_that_is_not_utf8_gives_valid_text(project):
    """The conversation is saved as UTF-8, so a bad name would break the channel."""
    real = os.path.join(os.fsencode(project), b"caf\xe9.log")
    with open(real, "wb") as f:
        f.write(b"x\n")
    os.symlink(real, project / "link.log")
    out = await read(project, "link.log")
    assert out["content"] == "1: x"
    out["path"].encode("utf-8")


async def test_a_huge_path_gives_a_short_error(project):
    out = await read(project, "a" * 100000)
    assert out["status"] == "error" and len(json.dumps(out)) < 2000


# --- clear errors ----------------------------------------------------------

async def test_errors_say_what_is_wrong(project):
    (project / "logs").mkdir()
    (project / "empty.log").write_text("")
    (project / "dump.bin").write_bytes(os.urandom(4096))
    (project / "erased.bin").write_bytes(b"\xff" * 4096)
    (project / "zeros.bin").write_bytes(b"\x00" * 4096)
    os.mkfifo(project / "pipe")
    refused(await read(project, ""), "path")
    refused(await read(project, "nope.log"), "no such file", "nope.log")
    refused(await read(project, "logs"), "folder")
    refused(await read(project, "pipe"), "not a regular file")
    refused(await read(project, "a\x00b"), "path")
    for name in ("dump.bin", "erased.bin", "zeros.bin"):
        refused(await read(project, name), "not a text file")
    assert (await read(project, "empty.log"))["total_lines"] == 0


async def test_an_unreadable_file_is_an_error(project, monkeypatch):
    (project / "a.log").write_text("x")
    def denied(*a, **k):
        raise PermissionError("denied")
    monkeypatch.setattr("pare.tools.read_file._load", denied)
    refused(await read(project, "a.log"), "denied")


async def test_refuses_a_file_too_big_to_scan(project, monkeypatch):
    monkeypatch.setattr("pare.tools.read_file._MAX_FILE_BYTES", 10)
    (project / "big.log").write_text("x" * 11)
    refused(await read(project, "big.log"), "too large")


# --- ranges and size -------------------------------------------------------

async def test_reads_a_range(project):
    (project / "a.log").write_text(numbered(50))
    out = await read(project, "a.log", start_line=10, end_line=12)
    assert out["content"] == "10: line 10\n11: line 11\n12: line 12"
    assert out["lines"] == [10, 12] and out["total_lines"] == 50


async def test_a_long_file_says_where_to_continue(project):
    (project / "a.log").write_text(numbered(5000, "x" * 40))
    seen, start = [], 1
    while start:
        out = await read(project, "a.log", start_line=start)
        assert len(out["content"]) <= 20000
        seen += [int(l.split(":")[0]) for l in out["content"].split("\n")]
        start = out.get("next_line")
    assert seen == list(range(1, 5001))


async def test_all_of_a_very_long_line_can_be_read(project):
    body = "".join(f"<{i}>" for i in range(12000))
    (project / "a.json").write_text("first\n" + body + "\nend\n")
    got, args, pages = "", {}, 0
    while args is not None:
        out = await read(project, "a.json", **args)
        assert len(out["content"]) <= 20000
        for piece in out["content"].split("\n"):
            label, text = piece.split(": ", 1)
            got += text if label.startswith("2") else ""
        args = ({"start_line": out["next_line"], "start_char": out.get("next_char")}
                if "next_line" in out else None)
        pages += 1
        assert pages < 20
    assert got == body
    assert out["content"].endswith("3: end")


async def test_the_page_size_follows_the_context_window(project):
    (project / "a.log").write_text(numbered(5000, "x" * 40))
    small = await read(project, "a.log", window=32768)
    assert 5000 < len(small["content"]) < 10000
    tiny = await read(project, "a.log", window=1)
    assert tiny["content"] and tiny["next_line"] > 1


async def test_bad_ranges_are_errors(project):
    (project / "a.log").write_text("x\n")
    for args in ({"start_line": 0}, {"start_line": "abc"}, {"start_line": 5, "end_line": 2}):
        refused(await read(project, "a.log", **args), "start_line")
    refused(await read(project, "a.log", start_line=9), "past the end")


@pytest.mark.parametrize("none", [None, "", "None"])
async def test_empty_options_count_as_not_given(project, none):
    """Models send "None" for options they do not want."""
    (project / "a.log").write_text("x\n")
    out = await read(project, "a.log", start_line=none, end_line=none, search=none)
    assert out["content"] == "1: x" and "matches" not in out
    assert ("note" in out) == (none == "None")


async def test_null_is_a_real_search(project):
    """A likely word to look for in a crash log."""
    (project / "a.log").write_text("x\nnull pointer\n")
    assert (await read(project, "a.log", search="null"))["matches"] == 1


# --- search ----------------------------------------------------------------

async def test_search_returns_matches_with_lines_around_them(project):
    lines = [f"line {i}" for i in range(1, 31)]
    lines[9] = "Kernel PANIC - not syncing"
    lines[19] = "panic again"
    (project / "a.log").write_text("\n".join(lines))
    out = await read(project, "a.log", search="panic")
    assert out["matches"] == 2
    assert out["content"] == (
        "8- line 8\n9- line 9\n10: Kernel PANIC - not syncing\n11- line 11\n12- line 12\n"
        "--\n"
        "18- line 18\n19- line 19\n20: panic again\n21- line 21\n22- line 22")


async def test_search_is_plain_text_and_honors_the_range(project):
    (project / "a.log").write_text("a.b\naxb\na.b\n")
    out = await read(project, "a.log", search="a.b")
    assert out["matches"] == 2
    out = await read(project, "a.log", search="a.b", start_line=2)
    assert out["matches"] == 1 and "1" not in out["content"].split("\n")[0][:1]


async def test_search_without_a_match(project):
    (project / "a.log").write_text("x\n")
    out = await read(project, "a.log", search="panic")
    assert out["status"] == "ok" and out["matches"] == 0 and out["content"] == ""


async def test_many_matches_can_all_be_reached(project):
    (project / "a.log").write_text(numbered(3000, "error " + "x" * 30))
    seen, start = set(), 1
    while start:
        out = await read(project, "a.log", search="error", start_line=start)
        assert len(out["content"]) <= 20000
        seen |= {int(l.split(":")[0]) for l in out["content"].split("\n")}
        start = out.get("next_line")
    assert seen == set(range(1, 3001))


async def test_search_reaches_every_match_in_a_very_long_line(project):
    body = "".join(f"<hit {i}>" + "." * (i % 7) * 60 for i in range(600))
    (project / "a.json").write_text("before\n" + body + "\nafter\n")
    seen, args, pages = "", {}, 0
    while args is not None:
        out = await read(project, "a.json", window=32768, search="<HIT", **args)
        assert len(out["content"]) <= 10000
        if not args:
            assert out["matches"] == 600
        seen += out["content"]
        args = ({"start_line": out["next_line"], "start_char": out.get("next_char")}
                if "next_line" in out else None)
        pages += 1
        assert pages < 60
    assert all(f"<hit {i}>" in seen for i in range(600))


async def test_search_advances_even_on_the_smallest_page(project):
    (project / "a.json").write_text(("x" * 50 + "hit") * 400)
    args, pages, last = {}, 0, 0
    while args is not None:
        out = await read(project, "a.json", window=1, search="hit", **args)
        args = ({"start_line": out["next_line"], "start_char": out.get("next_char")}
                if "next_line" in out else None)
        if args:
            assert args["start_char"] > last
            last = args["start_char"]
        pages += 1
    assert 1 < pages < 30 and out["matches"] > 0


async def test_no_next_line_when_only_surrounding_lines_are_left(project):
    (project / "a.log").write_text("hit " + "x" * 900 + "\n" + "y" * 900 + "\n")
    out = await read(project, "a.log", window=1, search="hit")
    assert out["matches"] == 1 and "next_line" not in out


async def test_a_search_term_has_a_length_limit(project):
    (project / "a.log").write_text("x\n")
    refused(await read(project, "a.log", search="x" * 5000), "search")


# --- messy logs ------------------------------------------------------------

async def test_cleans_a_serial_log_and_says_so(project):
    (project / "uart.log").write_bytes(
        b"\x00\x00\x1b[1;32mU-Boot\x1b[0m 2013\r\n"
        b"load 10%\rload 90%\r\n"
        b"tab\there \x07\xe2\x80\xae" b"end\r\n" + b"\x00" * 20)
    out = await read(project, "uart.log")
    assert out["content"] == "1: U-Boot 2013\n2: load 10% load 90%\n3: tab\there end\n4: "
    assert "24" not in out["content"]
    assert out["removed"] == "22 NUL bytes and 4 other control codes"


async def test_search_matches_text_split_by_junk(project):
    (project / "uart.log").write_bytes(b"ker\x00nel \x1b[31mpa\x1b[0mnic\n")
    assert (await read(project, "uart.log", search="kernel panic"))["matches"] == 1


async def test_a_clean_file_reports_nothing_removed(project):
    (project / "a.log").write_bytes("caf\u00e9 \u2713\r\n".encode())
    out = await read(project, "a.log")
    assert out["content"] == "1: caf\u00e9 \u2713" and "removed" not in out


async def test_carriage_returns_do_not_take_quadratic_time(project):
    """The pattern engine holds the interpreter lock, so this would stall the daemon."""
    import time
    (project / "a.log").write_bytes(b"start" + b"\r" * 20000 + b"x\n")
    began = time.perf_counter()
    out = await read(project, "a.log")
    assert time.perf_counter() - began < 0.5
    assert out["content"] == "1: start x"


async def test_a_match_on_every_short_line_stays_small_in_memory(project):
    import tracemalloc
    (project / "a.log").write_bytes(b"a\n" * 200000)
    tracemalloc.start()
    out = await read(project, "a.log", search="a")
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert out["matches"] == 200000
    assert peak < 8_000_000


async def test_carriage_returns_alone_can_end_lines(project):
    (project / "a.log").write_bytes(b"one\rtwo\rthree\r")
    assert (await read(project, "a.log"))["content"] == "1: one\n2: two\n3: three"


async def test_an_idle_line_before_a_log_is_not_binary(project):
    (project / "a.log").write_bytes(b"\x00" * 300 + b"U-Boot 2013\n")
    assert (await read(project, "a.log"))["content"] == "1: U-Boot 2013"


@pytest.mark.parametrize("head", [b"\x7fELF", b"PK\x03\x04", b"SQLite format 3\x00", b"\x1f\x8b"])
async def test_known_binary_formats_are_refused(project, head):
    (project / "f").write_bytes(head + b"mostly readable text " * 50)
    refused(await read(project, "f"), "not a text file")


async def test_removes_whole_terminal_sequences_and_hidden_characters(project):
    (project / "a.log").write_bytes(
        "\x1b7\x1b8\x1b=\x1bPq#0\x1b\\# ls\u200b\U000e0041\n".encode())
    assert (await read(project, "a.log"))["content"] == "1: # ls"


# --- wiring ----------------------------------------------------------------

def test_the_agent_offers_it_and_the_prompt_mentions_it():
    from pathlib import Path
    import pare
    assert ReadFile in PareAgent.tools
    assert "`read_file`" in (Path(pare.__file__).parent / "prompts/system.md").read_text()
