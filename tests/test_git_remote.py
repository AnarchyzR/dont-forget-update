"""Tests for git sources outside GitHub. Part 1 offline (security), part 2 network (skipped when offline).
Run: python tests/test_git_remote.py"""
import os, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp()
os.environ["DONT_FORGET_UPDATE_LANG"] = "en"
import check

# ---- 1. offline: which URLs are accepted ----
n = check.norm_repo
assert n("https://github.com/o/r.git") == "o/r" and n("git@github.com:o/r.git") == "o/r" and n("ssh://git@github.com/o/r") == "o/r"
assert n("https://gitlab.com/g/sub/p") == "https://gitlab.com/g/sub/p" and n("https://git.exemple.fr:8443/x/y.git") == "https://git.exemple.fr:8443/x/y"
for bad in ["ext::sh -c touch /tmp/x", "file:///etc", "http://gitlab.com/a/b", "git@gitlab.com:a/b.git", "ssh://git@gitlab.com/a/b",
            "https://github.com/../x", "https://gitlab.com/a/../b", "", None, "https://localhost", "-oProxyCommand=x"]:
    assert n(bad) is None, bad

# ---- 2. a booby-trapped URL must run NOTHING, even if it reached git ----
flag = Path(tempfile.mkdtemp()) / "pwned"
r = check.compare_git(f"ext::sh -c 'touch {flag}'", "a" * 40)
assert r["status"] == "ERROR" and not flag.exists(), r
r = check.compare_git("file:///nonexistent", "a" * 40)
assert r["status"] == "ERROR", r

# ---- 3. invalid data: never put in an API URL ----
assert check.compare("o/r/../../x", "a" * 40)["status"] == "ERROR"
assert check.compare("o/r", "zz")["status"] == "ERROR"
assert check.compare("o/r", "a" * 40, to="../x")["status"] == "ERROR"

# ---- 4. global deadline: a slow job does not block ----
t = time.time()
out = check.run_all([lambda: 1, lambda: time.sleep(5)], timeout=1)
assert out == [1, None] and time.time() - t < 3, (out, time.time() - t)

# ---- 4b. slow or refused clone while ls-remote sees something new: it is LATE (detail missing), not an error ----
real_git = check._git
def fake(args, cwd=None, timeout=15):
    if args[0] == "ls-remote":
        return subprocess.CompletedProcess(args, 0, "b" * 40 + "\tHEAD\n", "")
    raise subprocess.TimeoutExpired(args, timeout)
check._git = fake
r = check.compare_git("https://gitlab.com/a/b", "a" * 40)
assert r["status"] == "LATE" and r["head"] == "b" * 40 and "not computed" in r["detail"], r
check._git = real_git

# ---- 4c. silent git server (accepts the connection, never answers): real deadline, no git process left ----
import socket, threading
srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(5)
keep = []; threading.Thread(target=lambda: [keep.append(srv.accept()[0]) for _ in range(5)], daemon=True).start()
t = time.time()
r = check.compare_git(f"https://127.0.0.1:{srv.getsockname()[1]}/x/y", "a" * 40)
assert r["status"] == "ERROR" and "timed out" in r["detail"] and time.time() - t < 14, (r, time.time() - t)

# ---- 5. network (real public GitLab) ----
URL = "https://gitlab.com/inkscape/extensions"
try:
    head = check._git(["ls-remote", URL, "HEAD"], timeout=20).stdout.split()[0]
except Exception:
    print("offline: network part skipped"); print("offline tests OK"); sys.exit(0)
assert check.compare_git(URL, head)["status"] == "UPTODATE"
tmp = tempfile.mkdtemp()
subprocess.run(["git", "clone", "--bare", "--filter=blob:none", "--no-tags", "-q", URL, tmp + "/r"], check=True, timeout=120)
old = subprocess.run(["git", "rev-list", "--skip=25", "-n", "1", "HEAD"], cwd=tmp + "/r", capture_output=True, text=True).stdout.strip()
r = check.compare_git(URL, old)
assert r["status"] == "LATE" and r["detail"].startswith("25 commit") and len(r["commits"]) == 8 and r["head"] == head, r
r = check.compare_git(URL, "1" * 40)
assert r["status"] == "LATE" and "not found" in r["detail"], r  # rewritten history / unknown sha
t = time.time()
r = check.compare_git("https://gitlab.com/ce-depot/nexiste-pas-du-tout", head)
assert r["status"] == "ERROR" and "private" in r["detail"] and time.time() - t < 20, r  # no password window, no endless wait
print("all git tests pass")
