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
os.environ["HOME"] = os.environ["USERPROFILE"] = str(tmp)  # ~/.agents of this PC stays out
os.environ["DONT_FORGET_UPDATE_LANG"] = "en"
os.environ["DONT_FORGET_UPDATE_CONFIG"] = str(conf)
os.chdir(tmp)
import check

assert {r.name for r in check.project_roots()} >= {"D_proj"}, "custom project not seen"
assert {r.name for r in check.skill_roots()} >= {"D_skills", "skills"}, "custom skills folder not seen"
t = [x for x in check.targets() if x[0] == "skill"]
assert [x[1:4] for x in t] == [("mon-skill", "o/r", "abcdef1234567")] and t[0][4] == "skills/mon-skill", t
assert any("skill autre" in u for u in check.untracked()), "skill without provenance not reported"
found, skipped = check.mcp_scan()
assert sorted((k[1], k[2]) for k in found) == [("@scope/pkg", "1.2.3"), ("pkg2", "0.1.0")], found  # full path / options ignored
assert {n for n, _ in skipped} == {"b", "d"}, skipped  # unpinned, node outside node_modules: listed, never silent
assert check.vkey("0.0.87") > check.vkey("0.0.9") and check.vkey("1.10.0") > check.vkey("1.9.9") and check.vkey("2.0.0-rc1") == (2, 0, 0)
check.compare = lambda *a, **k: dict(status="LATE", detail="1 commit(s)", url="", commits=[], head="h")  # offline
check.scan_pkgs = lambda *a: []
check.uv_tools = lambda: ([], [], [])  # `uv tool` is machine-wide: isolate it from the test
assert check.scan() == [], "ignore (case-insensitive) not honoured"
conf.write_text("{ceci n'est pas du json")
assert check.user_conf() == {}, "a broken config must be ignored without crashing"
# source without https://, unreadable PROVENANCE.txt, backup outside the skills folders
conf.write_text(json.dumps({"skills_dirs": [str(perso)]}))
prov = perso / "mon-skill/PROVENANCE.txt"
prov.write_text("source: github.com/o/r, commit abcdef1234567\nlocal: modifié\n", encoding="utf8")
assert check.provenance(prov) == ("o/r", "abcdef1234567", None, True, None), check.provenance(prov)
assert [x[5].get("local") for x in check.targets() if x[1] == "mon-skill"] == [True]
for text, why in (("source: http://github.com/o/r, commit abcdef1234567", "URL refused"), ("commit abcdef1234567", "no repository URL"), ("source: github.com/o/r", "no commit")):
    prov.write_text(text)
    assert any("mon-skill" in u and why in u for u in check.untracked()), (text, check.untracked())
    assert not [x for x in check.targets() if x[1] == "mon-skill"], text
# folder in parentheses: any folder, but a lone word only if it is the skill's own name (else a branch, a licence...)
for text, want in (("tools/my-skill", "tools/my-skill"), ("mon-skill", "mon-skill"), ("main", None), ("../../x", None), ("a/skills/b", "a/skills/b")):
    prov.write_text(f"Source : https://github.com/o/r ({text}), commit abcdef1234567")
    assert check.provenance(prov)[2] == want, (text, check.provenance(prov))
a, b = check.backup_skill(prov.parent), check.backup_skill(prov.parent)
assert a.parent == (home / "dont-forget-update-backups").resolve() and a != b and (a / "SKILL.md").exists(), (a, b)
assert [p.name for p in perso.iterdir()] == ["mon-skill"], "backup left beside the skill"
conf.write_text(json.dumps({"skills_dirs": [str(perso)], "backup_dir": str(perso / "bak")}))
try:
    check.backup_skill(prov.parent)
    raise AssertionError("backup inside a skills folder accepted")
except ValueError:
    pass
# refused version: silent until a newer one
row = dict(type="skill", name="s", folder="f", status="LATE", head="aaa")
check.CACHE.write_text(json.dumps({"rows": [row]}))
assert check.dismiss(["other"]) == [] and check.dismiss([]) == ["s"]
assert check.is_dismissed(row, check._dismissed()) and not check.is_dismissed({**row, "head": "bbb"}, check._dismissed())
# cache signature: .claude.json rewritten by Claude Code must not count, a new MCP version must
cj = check.claude_json()
def write(v, n): cj.write_text(json.dumps({"numStartups": n, "mcpServers": {"x": {"command": "npx", "args": ["p@" + v]}}}))
write("1.0.0", 1); s1 = check.sig(); write("1.0.0", 2); assert check.sig() == s1, "cache thrown away for nothing"
write("1.1.0", 3); assert check.sig() != s1
# language on a server: LC_CTYPE/LC_ALL "C.UTF-8" must not hide LANG=fr, Claude Code's own setting wins
del os.environ["DONT_FORGET_UPDATE_LANG"]
def lang():
    check._LANG = None
    return check.lang()
for k in ("LC_MESSAGES", "LANGUAGE"):
    os.environ.pop(k, None)
os.environ.update(LC_ALL="C.UTF-8", LANG="fr_FR.UTF-8"); assert lang() == "fr"
os.environ["LANG"] = "en_US.UTF-8"; assert lang() == "en"
(home / "settings.json").write_text(json.dumps({"language": "french"})); assert lang() == "fr"
print("all tests pass")
