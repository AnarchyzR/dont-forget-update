# Changelog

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
