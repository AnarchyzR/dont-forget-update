"""Offline tests: MCP servers shipped in plugins, plugins updated by Claude Code itself, shared requests.
Run: python tests/test_plugin_extras.py"""
import contextlib, io, json, os, sys, tempfile, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

tmp = Path(tempfile.mkdtemp()).resolve()
home = tmp / "cfg"
os.environ.update(HOME=str(tmp), USERPROFILE=str(tmp), CLAUDE_CONFIG_DIR=str(home), DONT_FORGET_UPDATE_LANG="en",
                  DONT_FORGET_UPDATE_CONFIG=str(tmp / "none.json"), UV_TOOL_DIR=str(tmp / "uv"))
for k in ("XDG_STATE_HOME", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "FORCE_AUTOUPDATE_PLUGINS"):
    os.environ.pop(k, None)
os.chdir(tmp)
import check

check.project_roots = lambda: []
check.uv_tools = lambda: ([], [], [])
check.token = lambda: (None, "tok_none")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf8")


# --- MCP servers shipped in plugins: every place the docs allow, nothing outside the plugin's folder
npx = lambda p: {"command": "npx", "args": ["-y", p]}
one, two = tmp / "cache/one", tmp / "cache/two"
write(one / ".mcp.json", {"mcpServers": {"a": npx("a@1.0.0"), "loose": npx("loose"),
      "local": {"command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/node_modules/lib/cli.js"]}}})
write(one / "node_modules/lib/package.json", {"name": "lib", "version": "1.2.3"})
write(two / ".mcp.json", {"flat": npx("b@1.0.0")})  # without the "mcpServers" key
write(two / ".claude-plugin/plugin.json", {"name": "two", "mcpServers": ["./more.json", "../../secret.json", "./x.mcpb", {"inline": npx("c@1.0.0")}]})
write(two / "more.json", {"mcpServers": {"more": npx("d@1.0.0")}})
write(tmp / "secret.json", {"mcpServers": {"outside": npx("e@1.0.0")}})
write(home / "plugins/installed_plugins.json", {"plugins": {
    "one@mk": [{"scope": "user", "installPath": str(one)}, {"scope": "project", "installPath": str(one)}],
    "two@mk": [{"scope": "user", "installPath": str(two)}], "none@mk": [{"scope": "user"}]}})
write(home / "plugins/known_marketplaces.json", {})
write(check.claude_json(), {"mcpServers": {"mine": npx("a@1.0.0")}})
found, skipped = check.mcp_scan()
got = {s: (c["name"], c["current"], c.get("plugin")) for c in found.values() for s in c["servers"]}
assert got == {"mine": ("a", "1.0.0", None), "one:a": ("a", "1.0.0", "one@mk"), "one:local": ("lib", "1.2.3", "one@mk"), "two:flat": ("b", "1.0.0", "two@mk"),
               "two:inline": ("c", "1.0.0", "two@mk"), "two:more": ("d", "1.0.0", "two@mk")}, got
assert dict(skipped).keys() == {"one:loose"}, skipped

# --- in the report with the reason, silent at startup (the user cannot update them), never dismissed for the user
check._get_json = lambda u: {"version": "2.0.0"}


def run(*argv):
    sys.argv = ["check.py", *argv]
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    real, os._exit = os._exit, lambda c: (_ for _ in ()).throw(SystemExit(c))
    with contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
        check.main()
    os._exit, check.DEADLINE = real, None
    out.flush()
    return out.buffer.getvalue().decode("utf8")


check.api = lambda p: {}
report = run("--report")
assert "LATE       npm-mcp b (server two:flat) — 1.0.0 → 2.0.0 (shipped in the plugin two@mk: its author updates it)" in report, report
notice = json.loads(run())["hookSpecificOutput"]["additionalContext"]
assert "npm-mcp a: 1.0.0 → 2.0.0" in notice and "npm-mcp b" not in notice and "npm-local lib" not in notice, notice
assert check.dismiss([]) == ["a"]

# --- plugins that Claude Code updates by itself: settings, then the marketplace entry, then the official names
auto = check.auto_updated
assert auto("claude-plugins-official", {}) and not auto("mk", {}) and not auto("knowledge-work-plugins", {})
assert auto("mk", {"autoUpdate": True}) and not auto("claude-plugins-official", {"autoUpdate": False})
write(home / "settings.json", {"extraKnownMarketplaces": {"mk": {"autoUpdate": False}}})
assert not auto("mk", {"autoUpdate": True})
os.environ["DISABLE_AUTOUPDATER"] = "1"
assert not auto("claude-plugins-official", {})
os.environ["FORCE_AUTOUPDATE_PLUGINS"] = "1"
assert auto("claude-plugins-official", {})

# --- the same question from many threads is asked once; an error is not remembered
calls = []


@check.once
def ask(x):
    calls.append(x)
    time.sleep(0.1)
    if len(calls) == 1:
        raise OSError("offline")
    return x


def quiet():
    with contextlib.suppress(OSError):
        ask("q")


ts = [threading.Thread(target=quiet) for _ in range(8)]
[t.start() for t in ts], [t.join() for t in ts]
assert calls == ["q", "q"], calls
print("all plugin extras tests pass")
