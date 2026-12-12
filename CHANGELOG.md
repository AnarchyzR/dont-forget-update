# Changelog

## [0.4.1] - 2026-12-12

- A package that changed its numbering is no longer "up to date" forever: `2025.1.14` installed, `2.4.3` the registry's latest (seen with `@modelcontextprotocol/server-filesystem`) is reported late, with the reason. A pre-release you chose on purpose stays up to date, and `1.0.0-beta.2` → `1.0.0` is an update.
- Git clones: `git status` runs with `GIT_OPTIONAL_LOCKS=0`, so the check never rewrites the index of your repository.
- New offline test: `tests/test_versions.py`.

## [0.4.0] - 2026-12-12

- Every MCP server found in a config is in the report: up to date, late, or `NOT TRACKED` with the reason.
- Followed now: `node` + a local `node_modules` package, `uvx` (PyPI or git commit), `bunx`, `pnpm dlx`, `yarn dlx`, `npm exec`, `cmd /c`, `python -m` in a venv.
- Git clones in a skills folder, or listed in `git_dirs`, are followed; with local changes, no automatic install.
- Options: `claude_desktop` (its MCP servers), `global_tools` (`npm ls -g`, `pipx list`, in `--report` only).
- Startup hook: `python` is tried only when `python3` does not work, no longer after any failure.

## [0.3.0] - 2026-12-12

- Skills installed with `npx skills` are followed, from its global lock (`~/.agents/.skill-lock.json`, or under `$XDG_STATE_HOME`) and project locks (`skills-lock.json`).
- Skills that declare `metadata.source` in SKILL.md ([skill-check convention](https://github.com/louis8408/skill-check/blob/main/CONVENTION.md)) are followed.
- `.agents/skills` folders are scanned. One row per skill: `PROVENANCE.txt`, then lock, then `metadata.source`.
- What cannot be followed is listed under `NOT TRACKED` with the reason.

## [0.2.1] - 2026-12-12

- Startup is information only, no question any more: an unattended session is not diverted. Review with `/dont-forget-update:audit`.
- A refused version (`/dont-forget-update:audit no`) is not announced again until a newer one is out.
- The cache is no longer thrown away each time Claude Code rewrites `.claude.json`.
- Language: Claude Code's `language` setting is used, and `C.UTF-8` no longer hides `LANG=fr_FR` on Linux servers.
- A skill without a repository folder in `PROVENANCE.txt`: the whole repository is never copied into it.
- `PROVENANCE.txt`: a source written without `https://` (`github.com/owner/repo`) is now read.
- An unreadable `PROVENANCE.txt` is listed under `NOT TRACKED` with the reason instead of being skipped.
- Skill backups go to `~/.claude/dont-forget-update-backups/` (or `backup_dir`), no longer beside the skill where they were loaded as a duplicate. Move any old `*.bak-YYYYMMDD` folder out of your skills folders.
- A `local: modified` line in `PROVENANCE.txt`: the delay is reported, but no automatic install is offered.

## [0.2.0] - 2026-12-12

First public release.

- Startup notice of available updates for plugins, skills, MCP servers (npm) and CLI tools (uv, git).
- Audit of the diff for malicious code before any install; nothing is installed without an explicit OK.
- GitHub and other https git hosts; English and French.
