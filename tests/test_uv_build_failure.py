"""Regression: a build failure during a `uv tool` update must NEVER delete the installed tool.
Measured: `--force` deletes it, `--reinstall` does not. Skipped when uv is missing. Run: python tests/test_uv_build_failure.py"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

if not shutil.which("uv"):
    print("uv missing: test skipped"); sys.exit(0)
root = Path(tempfile.mkdtemp())
pkg = root / "pkg"; pkg.mkdir()
(pkg / "demo_build_fail.py").write_text("def main(): print('ok')\n")
(pkg / "setup.py").write_text("import os\nfrom setuptools import setup\nif os.environ.get('FAIL_BUILD'): raise SystemExit('simulated C compilation failure')\nsetup(py_modules=['demo_build_fail'])\n")
def project(v):
    (pkg / "pyproject.toml").write_text(f'[build-system]\nrequires=["setuptools"]\nbuild-backend="setuptools.build_meta"\n[project]\nname="demo-build-fail"\nversion="{v}"\n[project.scripts]\ndemo-build-fail="demo_build_fail:main"\n')
env = dict(os.environ, UV_TOOL_DIR=str(root / "t"), UV_TOOL_BIN_DIR=str(root / "b"))
def uv(*a, fail=False):
    e = dict(env, FAIL_BUILD="1") if fail else env
    return subprocess.run(["uv", "tool", *a], capture_output=True, text=True, env=e, timeout=120)
def installed():
    return uv("list").stdout.strip()
project("1.0"); assert uv("install", str(pkg)).returncode == 0 and "v1.0" in installed()
project("2.0")
assert uv("install", "--reinstall", str(pkg), fail=True).returncode != 0 and "v1.0" in installed(), "--reinstall must leave the old tool"
assert uv("install", str(pkg), fail=True).returncode != 0 and "v1.0" in installed(), "so must no option"
project("1.0"); assert "v1.0" in installed()
project("2.0"); assert uv("install", "--reinstall", str(pkg)).returncode == 0 and "v2.0" in installed()
shutil.rmtree(root, ignore_errors=True)
print("uv tests pass (--reinstall is safe)")
