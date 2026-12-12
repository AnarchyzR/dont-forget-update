"""Offline tests of the version comparison of registry packages (npm, PyPI). Run: python tests/test_versions.py"""
import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
os.environ["DONT_FORGET_UPDATE_LANG"] = "en"
import check


def row(cur, last):
    return check._pkg_row("npm-mcp", "pkg", cur, lambda: last, "https://example.org")


cases = [
    ("1.0.0", "1.2.0", "LATE"),            # plain update
    ("1.2.0", "1.2.0", "UPTODATE"),        # same version
    ("2025.1.14", "2.4.3", "LATE"),        # the package moved from dates to semver (@modelcontextprotocol/server-filesystem)
    ("2.0.0-beta.3", "1.9.0", "UPTODATE"),  # a pre-release taken on purpose, ahead of the stable line
    ("1.0.0-beta.2", "1.0.0", "LATE"),     # the stable release of that pre-release is out
    ("1.0.0rc1", "1.0.0", "LATE"),         # same, PyPI spelling
    ("1.0.0", "1.0.0-next.1", "UPTODATE"), # registry's latest is a pre-release of the same number: not an update
]
for cur, last, want in cases:
    r = row(cur, last)
    assert r["status"] == want, (cur, last, r)
assert "numbering" in row("2025.1.14", "2.4.3")["detail"]
print("all version tests pass")
