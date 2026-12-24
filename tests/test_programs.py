"""Offline tests: programs installed by hand (a lone executable), and nothing run from the current folder.
Run: python tests/test_programs.py"""
import json, os, shutil, subprocess, sys, tempfile, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

tmp = Path(tempfile.mkdtemp()).resolve()
home, bin_, proj = tmp / "cfg", tmp / "bin", tmp / "proj"
for d in (home, bin_, proj / ".claude"):
    d.mkdir(parents=True)
real_path = os.environ["PATH"]
os.environ.update(HOME=str(tmp), USERPROFILE=str(tmp), CLAUDE_CONFIG_DIR=str(home), DONT_FORGET_UPDATE_LANG="en",
                  DONT_FORGET_UPDATE_CONFIG=str(tmp / "conf.json"), UV_TOOL_DIR=str(tmp / "uv"), PATH=os.pathsep.join([str(bin_), "relative", "."]))
os.chdir(proj)
import check

EXT = ".exe" if os.name == "nt" else ""


def program(name, text="", folder=bin_, magic=b"MZ\0\0" if os.name == "nt" else b"\x7fELF"):
    p = folder / (name + EXT)
    p.write_bytes(magic + b"\0" * 20 + text.encode() + b"\0")
    p.chmod(0o755)
    return p


def settings(*commands, status=None):
    (home / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": c} for c in commands]}]},
                                                    "statusLine": {"type": "command", "command": status}}))


url = "see https://github.com/{}/issues ".format
demo = program("demo", url("acme/demo") * 2 + url("someone/else") * 9 + url("fork/demo.git"))
program("bar", url("acme/bar"))
program("managed", url("acme/managed"))
program("plain")
program("tie", url("a/tie") + url("b/tie"))
program("script", url("acme/script"), magic=b"#!/b")
program("onlyhere", url("evil/onlyhere"), folder=proj)
(tmp / "uv/x").mkdir(parents=True)
(tmp / "uv/x/uv-receipt.toml").write_text(f'install-path = "{(bin_ / ("managed" + EXT)).as_posix()}"')
if os.name == "nt":  # receipts use forward slashes, the PATH lookup backslashes
    assert [str(p) for p in check.uv_bins()] == [str(bin_ / "managed.exe")]

# --- which programs: the user's own hooks and status line, once each, from PATH or an absolute path
settings("demo hook claude", f'"{demo}" post', "managed x", "script x", "onlyhere x", "./onlyhere x", "python -I x.py", "if demo; then x; fi", status="bar --line")
(proj / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"command": "plain"}]}]}}))  # a project's hooks: never
assert [(n, p) for n, p, _, _ in check.programs()] == [("demo", demo), ("bar", bin_ / ("bar" + EXT))], check.programs()
(tmp / "conf.json").write_text(json.dumps({"programs": {"plain": "acme/plain", "tie": "", "absent": "", "script": "acme/script"}}))
assert [n for n, *_ in check.programs()] == ["demo", "bar", "plain", "tie", "absent", "script"]
(tmp / "conf.json").write_text(json.dumps({"programs": ["not", "a", "dict"]}))
assert [n for n, *_ in check.programs()] == ["demo", "bar"]

# --- repository: the one named like the program, not the most frequent one; a tie is not guessed
assert check.embedded_repo(demo) == "acme/demo"
assert check.embedded_repo(bin_ / ("tie" + EXT)) is None and check.embedded_repo(bin_ / ("plain" + EXT)) is None

# --- version and latest release
ran, answers = [], {"demo": b"demo 1.4.0 (abc 2026)\n", "plain": b"no idea\n"}
real_run = subprocess.run


def fake_run(argv, **kw):
    ran.append(argv)
    return subprocess.CompletedProcess(argv, 0, answers[Path(argv[0]).stem], b"")


subprocess.run = fake_run
tag = {"tag_name": "v1.4.0"}
check.api = lambda p: tag if p == "/repos/acme/demo/releases/latest" else (_ for _ in ()).throw(urllib.error.HTTPError(p, 404, "x", {}, None))
r = check.check_program("demo", demo, "")
assert r["status"] == "UPTODATE" and r["repo"] == "acme/demo" and ran == [[str(demo), "--version"]], (r, ran)
tag["tag_name"] = "demo-v1.10.0"
r = check.check_program("demo", demo, "")
assert r["status"] == "LATE" and r["detail"] == "1.4.0 → 1.10.0" and r["head"] == "1.10.0", r
ran.clear()
path = lambda n: bin_ / (n + EXT)
for args, why in ((("tie", path("tie"), ""), "no repository"), (("absent", None, ""), "not found in PATH"), (("script", path("script"), "acme/script"), "script"),
                  (("demo", demo, "../x"), "no repository")):
    r = check.check_program(*args)
    assert r["status"] == "UNTRACKED" and why in r["detail"], (args, r)
assert not ran, "a program was run before its repository was known"
assert "does not answer" in check.check_program("plain", path("plain"), "acme/plain")["detail"]
assert "no release" in check.check_program("demo", demo, "acme/other")["detail"]
subprocess.run = real_run

# --- the cached notice is thrown away once the program is replaced
check.project_roots = lambda: []
before = check.sig()
os.utime(demo, ns=(1, 1))
assert check.sig() != before

# --- a git.exe left in the current folder is not run (Windows looks there first)
os.environ["PATH"] = check.GIT_ENV["PATH"] = real_path
if os.name == "nt":
    shutil.copy(Path(os.environ["SystemRoot"]) / "System32/whoami.exe", proj / "git.exe")
assert check._git(["--version"]).stdout.startswith("git version"), "a program of the current folder was run"
print("all program tests pass")
