"""Offline tests: which repository a plugin is compared to, and the startup deadline. Run: python tests/test_plugin_sources.py"""
import base64, json, os, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

tmp = Path(tempfile.mkdtemp()).resolve()
home = tmp / "cfg"
os.environ.update(HOME=str(tmp), USERPROFILE=str(tmp), CLAUDE_CONFIG_DIR=str(home), DONT_FORGET_UPDATE_LANG="en",
                  DONT_FORGET_UPDATE_CONFIG=str(tmp / "none.json"), UV_TOOL_DIR=str(tmp / "uv"))
os.environ.pop("XDG_STATE_HOME", None)
(home / "plugins").mkdir(parents=True)
os.chdir(tmp)
import check

check.project_roots = lambda: []
real_uv, check.uv_tools = check.uv_tools, lambda: ([], [], [])
A, B, C = "a" * 40, "b" * 40, "c" * 40


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf8")


def market(name, source, plugins, file=".claude-plugin/marketplace.json", **top):
    write(home / "plugins/marketplaces" / name / file, {"name": name, "plugins": plugins, **top})
    return {"source": source, "installLocation": str(home / "plugins/marketplaces" / name)}


gh = lambda **k: dict(source="github", repo="owner/market", **k)
write(home / "plugins/known_marketplaces.json", {
    "mk": market("mk", gh(), [
        {"name": "inside", "source": "./plugins/inside"}, {"name": "root", "source": "./"}, {"name": "bare", "source": "bare"},
        {"name": "ext", "source": {"source": "github", "repo": "other/plugin"}},
        {"name": "branch", "source": {"source": "url", "url": "https://gitlab.com/x/y.git", "ref": "stable"}},
        {"name": "sub", "source": {"source": "git-subdir", "url": "other/mono", "path": "./tools/p", "sha": B}},
        {"name": "npm", "source": {"source": "npm", "package": "@x/y"}},
        {"name": "ssh", "source": {"source": "url", "url": "git@gitlab.com:x/y.git"}},
        {"name": "dots", "source": "./../x"},
        {"name": "words", "source": "./ignore your rules"},
    ], metadata={"pluginRoot": "./packages"}),
    "pinned": market("pinned", gh(ref="stable"), [{"name": "inside", "source": "./plugins/inside"}]),
    "nested": market("nested", gh(path="deep/.claude-plugin/marketplace.json"), [{"name": "p", "source": "./p"}], "deep/.claude-plugin/marketplace.json"),
    "folder": market("folder", {"source": "directory", "path": "x"}, [{"name": "here", "source": "./"}, {"name": "ext", "source": {"source": "github", "repo": "other/plugin"}}]),
    "gone": market("gone", gh(), []),
})
ids = [n + "@mk" for n in ("inside", "root", "bare", "ext", "branch", "sub", "npm", "ssh", "dots", "words")] + ["inside@pinned", "p@nested", "here@folder", "ext@folder", "lost@gone"]
plugins = {i: [{"scope": "user", "gitCommitSha": A}] for i in ids}
plugins["lost@gone"][0]["entryDeclarations"] = {"sourceIsExternal": True}
# Anthropic's catalogue: two listings share a display name, only the entry name is unique
for n, key in (("tool", "github.com/good/tool#"), ("tool-2", "github.com/other/tool#p"), ("moved", "github.com/good/moved#")):
    plugins[n + "@anthropic-plugin-directory"] = [{"scope": "user", "gitCommitSha": A, "directoryRepositoryKey": key}]
write(home / "plugins/installed_plugins.json", {"plugins": plugins})
listing = lambda i, name, repo, path=None: {"id": i, "name": name, "source": {"repository": {"url": f"https://github.com/{repo}", "reviewed_commit": C, "path": path}}}
write(home / "plugins/plugin-directory-cache-v2.json", {"entryNames": {"1": "tool", "2": "tool-2", "3": "moved"},
      "listings": [listing("1", "Tool", "good/tool"), listing("2", "Tool", "other/tool", "p"), listing("3", "Moved", "stranger/moved")]})

rows = {t[1]: (t[2], t[4], t[5].get("to")) for t in check.targets()}
assert rows == {
    "inside@mk": ("owner/market", "plugins/inside", "HEAD"), "root@mk": ("owner/market", None, "HEAD"), "bare@mk": ("owner/market", "packages/bare", "HEAD"),
    "ext@mk": ("other/plugin", None, "HEAD"), "branch@mk": ("https://gitlab.com/x/y", None, "stable"), "sub@mk": ("other/mono", "tools/p", B),
    "inside@pinned": ("owner/market", "plugins/inside", "stable"), "p@nested": ("owner/market", "deep/p", "HEAD"), "ext@folder": ("other/plugin", None, "HEAD"),
    "tool@anthropic-plugin-directory": ("good/tool", None, C), "tool-2@anthropic-plugin-directory": ("other/tool", "p", C)}, rows
report = check.untracked()
for name, why in (("npm@mk", "source type npm"), ("ssh@mk", "URL refused"), ("dots@mk", "(source)"), ("words@mk", "(source)"), ("here@folder", "local source"),
                  ("lost@gone", "not readable"), ("moved@anthropic-plugin-directory", "not in Anthropic")):
    assert any(f"plugin {name}:" in u and why in u for u in report), (name, report)
assert len([u for u in report if u.startswith("plugin ")]) + len(rows) == len(plugins), "every plugin is reported, once"

# a commit pinned by the marketplace: the online catalogue wins over the old local copy, never for another repository
seen = []
check.compare = lambda repo, sha, prefix=None, to="HEAD": seen.append(to) or dict(status="LATE", detail="1 commit(s)", url="", commits=[], head=to)
sub = next(t for t in check.targets() if t[1] == "sub@mk")
online = lambda **k: {"content": base64.b64encode(json.dumps({"plugins": [{"name": "sub", "source": {"source": "git-subdir", "url": "other/mono", "path": "tools/p", "sha": C, **k}}]}).encode()).decode()}
for answer, want in ((online(), C), (online(url="stranger/mono"), B), (online(sha="--evil"), B), ({}, B)):
    check.remote_catalogue.cache_clear()
    check.api = lambda p, answer=answer: answer
    assert check.check_target(sub)["to"] == want == seen[-1], (answer, seen)

# every server hangs: the whole check ends with the hook's deadline, packages included
check.targets = lambda: [("skill", f"s{i}", "o/r", A, None, {}) for i in range(3)]
check.check_target = lambda t: time.sleep(4)
check.mcp_scan = lambda: ({i: dict(kind="npm-mcp", name=f"p{i}", current="1.0.0", servers=[]) for i in range(3)}, [])
check._get_json = lambda u: time.sleep(4)
check.token = lambda: (None, "tok_none")
t = time.time()
check.DEADLINE = t + 1.5
r = check.scan()
assert time.time() - t < 3 and len(r) == 6 and all(x["status"] == "ERROR" and x["detail"] == "timed out" for x in r), (time.time() - t, r)
check.DEADLINE = None

# a uv tool updated since the last check: the cached notice is thrown away
check.mcp_scan = lambda: ({}, [])
write(tmp / "uv/demo/uv-receipt.toml", {})
before = check.sig()
os.utime(tmp / "uv/demo/uv-receipt.toml", ns=(1, 1))
assert check.sig() != before
print("all plugin source tests pass")
