# Changelog

## [0.6.0] - 2026-12-24

Programs you installed by hand are now followed. [rtk](https://github.com/rtk-ai/rtk) is a good example: a single `.exe` copied into a folder, that no package manager knows about.

- If a hook or the status line of your own `settings.json` runs such a program, it is found by itself. Its repository is read inside the file, and its version is compared with the latest GitHub release. Pre-releases are ignored.
- For any other program, add it to `"programs"` in the config file.
- To know the installed version, the check runs `<program> --version`. It does so only for the programs above, never for one named by a project.
- Security (Windows): a `git.exe`, `uv.exe` or `gh.exe` left in a project folder could be run in place of the real one if Claude Code did not already prevent it. The plugin now refuses it by itself.

### Français

Les programmes installés à la main sont maintenant suivis. [rtk](https://github.com/rtk-ai/rtk) en est un bon exemple : un simple `.exe` copié dans un dossier, qu'aucun gestionnaire de paquets ne connaît.

- Si un hook ou la barre d'état de ton propre `settings.json` lance un tel programme, il est trouvé tout seul. Son dépôt est lu dans le fichier, et sa version est comparée à la dernière publiée sur GitHub. Les versions d'essai sont ignorées.
- Pour un autre programme, ajoute-le à `"programs"` dans le fichier de config.
- Pour connaître la version installée, la vérification lance `<programme> --version`. Seulement pour les programmes ci-dessus, jamais pour un programme nommé par un projet.
- Sécurité (Windows) : un `git.exe`, `uv.exe` ou `gh.exe` posé dans un dossier de projet pouvait être lancé à la place du vrai si Claude Code ne l'empêchait pas déjà. Le plugin le refuse maintenant lui-même.

## [0.5.0] - 2026-12-24

0.4.1 could compare a plugin with the wrong repository, and sometimes offered an older version as an update. Both are fixed.

### Fixed

- Some marketplaces list plugins that live in another repository. Those plugins are now compared with their own repository, on the branch or commit the marketplace asks for.
- If you run a version newer than the registry's latest, you are no longer told to go back. `1.2` and `1.2.0` count as the same version.
- With a dead network, the startup check could run for 28 s. Claude Code stops it at 20 s, so you saw nothing. It now gives up after about 12 s and tells you what it could not check.
- 41 names in Anthropic's catalogue are shared by several plugins. The right one is now used.
- After you update a `uv` tool, its notice goes away at once. It could stay for 12 hours.
- `PROVENANCE.txt` accepts any folder of the repository, not only `skills/` and `plugins/`.
- One of the "check it yourself" commands in the README no longer gave the result it promised.

### Added

- `--report` lists the MCP servers that come inside your plugins. They are not announced at startup, because only the plugin's author can update them.
- `--report` marks the plugins that Claude Code updates by itself, without an audit.
- 26 skills from the same collection now take one GitHub request instead of 26. Without a GitHub login you only get 60 an hour.
- `plugin.json` declares the sites the plugin contacts.
- The tests run on Linux, Windows and macOS at every push.

### Security

- `/dont-forget-update:audit` used to pre-approve every shell command while reading code you do not trust yet. It now pre-approves only this plugin's own script, so you may see more permission prompts during an audit.
- Version numbers sent by npm and PyPI are checked and shortened before Claude sees them.

Not followed yet: plugins that a marketplace distributes through `npm`, `archive` or `command`. They are listed under `NOT TRACKED`.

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
