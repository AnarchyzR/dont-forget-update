"""Offline tests: `npx skills` lock files and metadata.source. Run: python tests/test_lock_sources.py"""
import json, os, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

tmp = Path(tempfile.mkdtemp())
home, proj, xdg = tmp / "home", tmp / "proj", tmp / "state"
for d in (home / ".claude", proj, xdg / "skills"):
    d.mkdir(parents=True)
os.environ.update(HOME=str(home), USERPROFILE=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude"), XDG_STATE_HOME=str(xdg),
                  DONT_FORGET_UPDATE_LANG="en", DONT_FORGET_UPDATE_CONFIG=str(tmp / "none.json"))
os.chdir(proj)
import check

check.project_roots = lambda: [proj]


def skill(folder, meta="", body="hello\n"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_bytes(f"---\nname: {folder.name}\n{meta}---\n{body}".encode())
    return folder


def entry(**kw):
    return {**dict(source="o/r", sourceType="github", sourceUrl="https://github.com/o/r.git", skillPath="skills/x/SKILL.md", skillFolderHash="a" * 40), **kw}


good = "c" * 40
(xdg / "skills/.skill-lock.json").write_text(json.dumps({"version": 3, "skills": {
    "pinned": entry(commit=good, ref="main"), "tree": entry(), "both": entry(commit=good),
    "npm": dict(entry(), sourceType="npm"), "dots": entry(skillPath="skills/../../etc/SKILL.md"),
    "ext": dict(entry(), sourceUrl="ext::sh -c id"), "badref": entry(commit=good, ref="--upload-pack=x"),
    "gone": entry(commit=good), "--evil": entry(commit=good)}}))
(proj / "skills-lock.json").write_text(json.dumps({"version": 2, "skills": {
    "local-pin": dict(source="o/r", sourceType="github", skillPath="skills/y/SKILL.md", commit=good, computedHash="x"),
    "nocommit": dict(source="o/r", sourceType="github", skillPath="SKILL.md", computedHash="x")}}))
for n in ("pinned", "tree", "both", "npm", "dots", "ext", "badref"):
    skill(home / ".agents/skills" / n)
skill(home / ".claude/skills/pinned")  # copy installed for Claude Code: still one row
(home / ".agents/skills/both/PROVENANCE.txt").write_text(f"Source : https://github.com/p/q, commit {good}\n")
for n in ("local-pin", "nocommit"):
    skill(proj / ".agents/skills" / n)
url = "https://github.com/acme/skills/tree/main/skills/deploy"
skill(home / ".claude/skills/quoted", f'metadata:\n  version: "1.4.0"\n  source: "{url}"\n')
skill(home / ".claude/skills/bare", f"metadata:\n  source: {url}  # upstream\n  version: 2.0\nlicense: MIT\n")
skill(home / ".claude/skills/relative", 'metadata:\n  source: "templates/x.md"\n')

rows = {t[1]: t for t in check.targets() if t[0] == "skill"}
assert sorted(t[1] for t in check.targets()if t[0] == "skill") == sorted(["both", "pinned", "tree", "local-pin", "quoted", "bare"]), sorted(rows)
assert rows["both"][2] == "p/q" and "lock" not in rows["both"][5], "PROVENANCE must win over the lock"
assert rows["pinned"][2:5] == ("o/r", good, "skills/x") and rows["pinned"][5]["to"] == "main", rows["pinned"]
assert rows["tree"][3] == "a" * 40 and rows["tree"][5]["check"] == "tree"
assert rows["local-pin"][5]["scope"] == "project"
assert rows["quoted"][5]["version"] == "1.4.0" and rows["bare"][5]["version"] == "2.0"
assert rows["quoted"][5]["source"] == dict(repo="acme/skills", ref="main", path="skills/deploy")

report = "\n".join(check.untracked())
for name, why in (("nocommit", "lock without commit"), ("npm", "source type npm"), ("dots", "skillPath"), ("ext", "URL refused"),
                  ("badref", "(ref)"), ("gone", "not installed"), ("relative", "metadata.source refused")):
    assert any(f"skill {name}" in l and why in l for l in report.splitlines()), (name, report)
assert "(name)" in report and "--evil" not in report, report
assert "skill quoted: no PROVENANCE" not in report and "skill pinned: no PROVENANCE" not in report, report

for bad in ("http://github.com/o/r", "ext::sh", "git@github.com:o/r", "https://github.com/o/r/tree/main/../x", "https://github.com/o/r/tree/-x/a"):
    assert check.parse_source(bad) is None, bad
assert check.parse_source("https://github.com/o/r") == dict(repo="o/r", ref="HEAD", path="")
assert check.parse_source("https://github.com/o/r/blob/v1/a/b/SKILL.md") == dict(repo="o/r", ref="v1", path="a/b")

# metadata.source: identical (CRLF and an added source line included), edited, higher version
folder = home / ".claude/skills/quoted"
up = (folder / "SKILL.md").read_bytes()
tree = lambda data: {"SKILL.md": check.blob_sha(data)}
judge = lambda theirs, version="1.4.0": check._judge(folder, tree(theirs), lambda: theirs.decode(), version, "u")
assert judge(up)["status"] == "UPTODATE"
(folder / "SKILL.md").write_bytes(up.replace(b"\n", b"\r\n"))
assert judge(up)["status"] == "UPTODATE"
assert judge(up.replace(f'  source: "{url}"\n'.encode(), b""))["status"] == "UPTODATE"
assert judge(up.replace(b"hello", b"bye"))["detail"].startswith("differs")
assert judge(up.replace(b"1.4.0", b"1.10.0"))["detail"] == "1.4.0 → 1.10.0"

# folder SHA of a lock without commit, repository root asked by ref name (the API then answers the commit SHA)
check.github_tree = lambda repo, ref: {"sha": "d" * 40, "tree": [{"type": "tree", "path": "skills/x", "sha": "e" * 40}]}
check.api = lambda p: {"commit": {"tree": {"sha": "f" * 40}}}
assert check.compare_tree("o/r", "e" * 40, "skills/x", "HEAD")["status"] == "UPTODATE"
assert check.compare_tree("o/r", "a" * 40, "skills/x", "HEAD")["status"] == "LATE"
assert [check.compare_tree("o/r", h * 40, "", "HEAD")["status"] for h in "dfa"] == ["UPTODATE", "UPTODATE", "LATE"]

# both locks are part of the cache signature
before = check.sig()
os.utime(proj / "skills-lock.json", ns=(1, 1))
assert check.sig() != before
print("all lock and source tests pass")
