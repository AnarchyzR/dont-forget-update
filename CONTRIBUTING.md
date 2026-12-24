# Contributing

Open source, commits welcome: bug reports, ideas, pull requests.

- **Idea or bug:** open an issue with what you saw and what you expected.
- **Pull request:** keep it small and focused. Run the tests first:
  `python tests/test_config.py`, `python tests/test_lock_sources.py`, `python tests/test_mcp_styles.py`, `python tests/test_versions.py`, `python tests/test_plugin_sources.py`, `python tests/test_plugin_extras.py`, `python tests/test_programs.py`, `python tests/test_git_remote.py` (network), `python tests/test_uv_build_failure.py` (needs `uv`).
- **New language:** add a block to the `MSG` table at the top of `scripts/check.py`.
- **Security:** the plugin never installs without an explicit OK and never runs code from the repositories it audits. A change that weakens this will not be merged.
- **Release:** bump `version` in `.claude-plugin/plugin.json` and add a `## [x.y.z]` section to `CHANGELOG.md`; the release is created automatically on push to `main`.

I maintain this when I have the time, so answers can take a while.
