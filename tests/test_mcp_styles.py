"""Offline tests: every way an MCP server or a tool can be installed. Run: python tests/test_mcp_styles.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

tmp = Path(tempfile.mkdtemp()).resolve()
home = tmp / "home"
(home / ".claude/skills").mkdir(parents=True)
os.environ.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "AppData"), CLAUDE_CONFIG_DIR=str(home / ".claude"),
                  DONT_FORGET_UPDATE_LANG="en", DONT_FORGET_UPDATE_CONFIG=str(tmp / "conf.json"))
os.environ.pop("XDG_STATE_HOME", None)
os.chdir(tmp)
import check

check.project_roots = lambda: []
check.uv_tools = lambda: ([], [], [])


def package(root, name, **kw):
    d = root / "node_modules" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "package.json").write_text(json.dumps({"name": name, "version": "1.2.3", **kw}))
    return str(d / "cli.js")


venv = tmp / "venv"
(venv / "lib/python3.13/site-packages/my_server-2.0.0.dist-info").mkdir(parents=True)
(venv / "pyvenv.cfg").write_text("home = x")
sha = "c" * 40
servers = {
    "cmd-npx": {"command": "C:\\Windows\\cmd.exe", "args": ["/C", "npx", "-y", "a@1.0.0"]},
    "cmd-string": {"command": "cmd", "args": ["/c", "npx -y b@1.0.0"]},
    "bash": {"command": "bash", "args": ["-c", "npx x@1.0.0"]},
    "scoped": {"command": "node", "args": [package(tmp / "opt", "@playwright/mcp"), "--headless"]},
    "plain": {"command": "node.exe", "args": ["--no-warnings", package(tmp / "opt", "plain")]},
    "private": {"command": "node", "args": [package(tmp / "opt", "secret", private=True)]},
    "dots": {"command": "node", "args": [str(tmp / "opt") + "/../opt/node_modules/plain/cli.js"]},
    "badname": {"command": "node", "args": [str(tmp / "opt") + "/node_modules/bad name;rm/cli.js"]},
    "elsewhere": {"command": "node", "args": ["server.js"]},
    "uvx-eq": {"command": "uvx", "args": ["--python", "3.12", "tool==0.1.0"]},
    "uvx-at": {"command": "uvx", "args": ["other@0.2.0"]},
    "uvx-loose": {"command": "uvx", "args": ["loose"]},
    "uvx-git": {"command": "uvx", "args": ["--from", f"git+https://github.com/o/r@{sha}", "serve"]},
    "uvx-ext": {"command": "uvx", "args": ["--from", f"git+ext::sh -c id@{sha}", "serve"]},
    "uvx-branch": {"command": "uvx", "args": ["--from", "git+https://github.com/o/r@main", "serve"]},
    "bunx": {"command": "bunx", "args": ["c@3.0.0"]},
    "pnpm": {"command": "pnpm", "args": ["dlx", "d@3.0.0"]},
    "yarn": {"command": "yarn", "args": ["dlx", "e@3.0.0"]},
    "npm": {"command": "npm", "args": ["exec", "--yes", "--package=f@3.0.0", "--", "f"]},
    "evil": {"command": "npx", "args": ["../x@1.0.0"]},
    "docker-latest": {"command": "docker", "args": ["run", "-i", "--rm", "-e", "K=v", "img"]},
    "docker-tag": {"command": "docker", "args": ["run", "-i", "ghcr.io/o/img:1.4"]},
    "pym": {"command": "python", "args": ["-m", "thing"]},
    "pyvenv": {"command": str(venv / "bin/python"), "args": ["-m", "my_server"]},
    "http": {"type": "http", "url": "https://example.com/mcp"},
    "weird": {"command": "deno", "args": []},
}
check.claude_json().write_text(json.dumps({"mcpServers": servers}))

found, skipped = check.mcp_scan()
rows = {s: (c["kind"], c.get("name") or c.get("repo"), c.get("current") or c.get("sha")) for c in found.values() for s in c["servers"]}
why = dict(skipped)
assert rows == {
    "cmd-npx": ("npm-mcp", "a", "1.0.0"), "cmd-string": ("npm-mcp", "b", "1.0.0"),
    "scoped": ("npm-local", "@playwright/mcp", "1.2.3"), "plain": ("npm-local", "plain", "1.2.3"),
    "uvx-eq": ("uvx", "tool", "0.1.0"), "uvx-at": ("uvx", "other", "0.2.0"), "uvx-git": ("uvx-git", "o/r", sha),
    "bunx": ("npm-mcp", "c", "3.0.0"), "pnpm": ("npm-mcp", "d", "3.0.0"), "yarn": ("npm-mcp", "e", "3.0.0"), "npm": ("npm-mcp", "f", "3.0.0"),
    "pyvenv": ("venv", "my-server", "2.0.0")}, rows
assert set(rows) | set(why) == set(servers) and not set(rows) & set(why), "every server is reported, once"
for name, text in (("bash", "-c"), ("private", "private"), ("dots", "path refused"), ("badname", "invalid package"), ("elsewhere", "node_modules"),
                   ("uvx-loose", "not pinned"), ("uvx-ext", "only https"), ("uvx-branch", "not pinned to a commit"), ("evil", "invalid package"),
                   ("docker-latest", "not pinned"), ("docker-tag", "not supported"), ("pym", "local Python"), ("http", "remote server"), ("weird", "deno")):
    assert text in why[name], (name, why[name])
assert all(any(f"MCP {n}:" in line for line in check.untracked()) for n in why)

# Claude Desktop only when asked
desk = check.desktop_config()
desk.parent.mkdir(parents=True)
desk.write_text(json.dumps({"mcpServers": {"desk": {"command": "npx", "args": ["g@1.0.0"]}}}))
assert "desk" not in [n for n, _, _ in check.mcp_servers()]
(tmp / "conf.json").write_text(json.dumps({"claude_desktop": True}))
assert "desk" in [n for n, _, _ in check.mcp_servers()]


# a git-cloned skill, with a real repository
def git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


skill = home / ".claude/skills/cloned"
skill.mkdir()
(skill / "SKILL.md").write_text("x")
git(skill, "init", "-q")
git(skill, "add", ".")
git(skill, "commit", "-qm", "x")
assert check.git_local(skill) == (None, "git_noorigin")
git(skill, "remote", "add", "origin", "ext::sh -c id")
assert check.git_local(skill) == (None, "git_url")
assert check.check_clone(skill)["status"] == "UNTRACKED"
git(skill, "remote", "set-url", "origin", "https://github.com/o/r.git")
info, why = check.git_local(skill)
assert info["repo"] == "o/r" and len(info["sha"]) == 40 and info["local"] is False and why is None, info
(skill / "SKILL.md").write_text("edited")
assert check.git_local(skill)[0]["local"] is True
# a filter written by the clone itself must never be run by the check
git(skill, "checkout", "-q", "SKILL.md")
marker = tmp / "ran"
git(skill, "config", "filter.x.clean", f"touch '{marker.as_posix()}'; cat")
(skill / ".git/info/attributes").write_text("* filter=x\n")
(skill / "SKILL.md").write_text("x")
os.utime(skill / "SKILL.md", ns=(1, 1))
assert check.git_local(skill)[0]["local"] is True and not marker.exists(), "a clone's filter was executed"
t = [x for x in check.targets() if x[1] == "cloned"]
assert t and t[0][5]["check"] == "clone", t
(tmp / "conf.json").write_text(json.dumps({"git_dirs": [str(skill), str(tmp / "nope")]}))
assert check.git_dirs() == [skill]

# global tools never run at startup, and the signature sees a local upgrade
before = check.sig()
(tmp / "opt/node_modules/plain/package.json").write_text(json.dumps({"name": "plain", "version": "1.3.0"}))
assert check.sig() != before
print("all MCP style tests pass")
