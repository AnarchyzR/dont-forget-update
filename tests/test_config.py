"""Offline tests of detection (custom folders, config, MCP, ignore). Run: python tests/test_config.py"""
import json, os, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

tmp = Path(tempfile.mkdtemp())
home = tmp / "cfg"; (home / "plugins").mkdir(parents=True)
perso = tmp / "D_skills"; (perso / "mon-skill").mkdir(parents=True)
proj = tmp / "D_proj"; (proj / ".claude/skills/autre").mkdir(parents=True)
mcp = tmp / "mes-mcp.json"

(perso / "mon-skill/SKILL.md").write_text("x")
(perso / "mon-skill/PROVENANCE.txt").write_text("Source : https://github.com/o/r (skills/mon-skill), commit abcdef1234567\n")
(proj / ".claude/skills/autre/SKILL.md").write_text("x")  # sans provenance -> NON SUIVI
(proj / ".mcp.json").write_text(json.dumps({"mcpServers": {"a": {"command": "npx", "args": ["-y", "@scope/pkg@1.2.3"]}, "b": {"command": "npx.cmd", "args": ["libre"]}}}))
mcp.write_text(json.dumps({"mcpServers": {"c": {"command": "C:/x/npx", "args": ["--yes", "pkg2@0.1.0", "--flag"]}, "d": {"command": "node", "args": ["x.js"]}}}))
conf = tmp / "ug.json"
conf.write_text(json.dumps({"projects": [str(proj), str(tmp / "absent")], "skills_dirs": [str(perso)], "mcp_files": [str(mcp), str(tmp / "nope.json")], "ignore": ["Mon-Skill"]}))

os.environ["CLAUDE_CONFIG_DIR"] = str(home)
os.environ["DONT_FORGET_UPDATE_LANG"] = "en"
os.environ["DONT_FORGET_UPDATE_CONFIG"] = str(conf)
os.chdir(tmp)
import check

assert {r.name for r in check.project_roots()} >= {"D_proj"}, "custom project not seen"
assert {r.name for r in check.skill_roots()} >= {"D_skills", "skills"}, "custom skills folder not seen"
t = [x for x in check.targets() if x[0] == "skill"]
assert [x[1:4] for x in t] == [("mon-skill", "o/r", "abcdef1234567")] and t[0][4] == "skills/mon-skill", t
assert any("skill autre" in u for u in check.untracked()), "skill without provenance not reported"
pinned, loose = check.mcp_npx()
assert pinned == [("@scope/pkg", "1.2.3"), ("pkg2", "0.1.0")], pinned  # npx.cmd / full path / options ignored
assert loose == ["libre"], loose
assert check.vkey("0.0.87") > check.vkey("0.0.9") and check.vkey("1.10.0") > check.vkey("1.9.9") and check.vkey("2.0.0-rc1") == (2, 0, 0)
check.compare = lambda *a, **k: dict(status="LATE", detail="1 commit(s)", url="", commits=[], head="h")  # offline
check.scan_pkgs = lambda: []
check.uv_tools = lambda: ([], [], [])  # `uv tool` is machine-wide: isolate it from the test
assert check.scan() == [], "ignore (case-insensitive) not honoured"
conf.write_text("{ceci n'est pas du json")
assert check.user_conf() == {}, "a broken config must be ignored without crashing"
print("all tests pass")
