<p align="center"><img src="assets/banner.svg" alt="Don't Forget Update: a sleepy brain forgetting its updates" width="100%"></p>

# Don't Forget Update

**A Claude Code plugin that remembers your updates for you, then reads the diff before you accept them.**

Plugins, skills, MCP servers and CLI tools go stale without telling you. At session start, *Don't Forget Update* checks everything you have installed against its upstream source. If something is behind, it says so, without asking anything (unattended sessions are not diverted). `/dont-forget-update:audit` starts an audit of the diff for malicious code. Nothing is ever installed without your explicit OK.

[English](README.md) · [Français](README.fr.md)

---

## Why this exists

I looked for something like this and found nothing, apart from Claude Code updating its own plugins by itself. But plugins, skills, MCP servers and tools come from many GitHub repositories, and nobody wants to check by hand whether each one has an update. So this plugin does it for any GitHub repository (and other git hosts): simple, quick, and it reads the diff before you accept anything.

## See it work

A real run, on a demo setup with generic data (copied from a real run, here **without** a GitHub login so the anonymous limit shows; `~` = home folder; long lines wrapped, commit lists cut to 3 lines).

**1. Session start** (one line in the chat, nothing else when everything is up to date):

```text
Don't forget update found 3 available updates:
  1) ui-ux-pro-max (plugin, 65 commits since your version)
  2) inkscape-helper (skill, 31 commits since your version)
  3) @playwright/mcp (npm-mcp, 0.0.84 → 0.0.87).
Review: /dont-forget-update:audit · Not this version: /dont-forget-update:audit no
```

**2. `python scripts/check.py --report`** (what it sees, and why):

```text
LATE       plugin ui-ux-pro-max@ui-ux-pro-max-skill — 65 commit(s)
           · fix(design-system): use Optional[str] for Python 3.9 compatibility (#654)
           · docs(zh): sync MiniMax Code and preview --ui-direction docs with README (#653)
           · docs(skill): add reference TOCs, direct SKILL.md links, and explicit search conditio…
           · …
UP TO DATE skill deslop — 2 commits elsewhere in the repository, nothing in skills/frontend-design
LATE       skill inkscape-helper — 31 commit(s)
           · ci: fix windows tests
           · Updating extensions and tests to use 1.5 page format: - CGM importer - docinfo - gui…
           · Updating page definitions for Inkscape 1.5 compatibility
           · …
LATE       npm-mcp @playwright/mcp — 0.0.84 → 0.0.87
NOT TRACKED skill my-own-skill: no PROVENANCE.txt (local or unknown source)

GitHub: requests made by THIS PC without GitHub login (anonymous limit: 60 requests/h); 54/60 left
  this hour.

Folders scanned:
  Claude config: ~/.claude  ·  MCP: ~/.claude/.claude.json
  project: ~/my-project
  skills: ~/.claude/skills
  dont-forget-update config file: ~/.claude/dont-forget-update.json (absent or empty)
  Items elsewhere? Add their folders to that file: see the header of check.py / the README.

3 late, 0 error(s), 4 checked.
```

**3. You answer *Yes*:** the `/dont-forget-update:audit` skill clones the diff into a temp folder (read, never run), checks the repository identity, and scans for new hooks, MCP servers, network calls, obfuscation, secret access and hidden instructions. Example, from a real audit run on a public plugin (about 285 files, 65 commits):

| Check | Result |
|---|---|
| Repository identity | same repo as installed, not a fork, not archived, organisation account, 162k stars |
| Hooks / MCP servers added | none |
| New network targets in code | 1, optional (`api.uberllm.dev`, a logo-generation provider needing its own key) |
| Dynamic execution / obfuscation | none (new `subprocess` calls are in tests, plus a whitelisted `npx` call) |
| Binaries, permission changes, hidden instructions | none |
| **Verdict** | **RAS, nothing suspicious**; asks *Install? / Not now / Show full diff* |

---

## What it can update

| Source | Detected | Audit + update | Tested |
|---|---|---|---|
| Plugin from a GitHub or https git marketplace, in its own repository or another one, all scopes (user / project / local) | yes | yes; if the plugin freezes its `version`, falls back to uninstall + reinstall | **real**, isolated config (old commit simulated) |
| Plugin from Anthropic's catalogue | yes (installed commit vs the commit Anthropic validated) | `claude plugin update` | detection real; a genuinely late plugin not exercised |
| Skill with a `PROVENANCE.txt` (partial copies fine: only your folder is compared) | yes | diff against your local edits, copies only the files you kept | detection real; copy step written, not run |
| `uv tool` from PyPI | yes | `uv tool install --reinstall pkg==new` + automatic rollback | **real**, isolated tool dir |
| `uv tool` from a git commit | yes | `uv tool install --reinstall git+…@head` | detection real; failed builds proven harmless (see below) |
| MCP server started with `npx pkg@version` | yes | audit via `npm pack` diff; edits the pinned version | audit real; JSON edit not run |
| Program installed by hand (a lone `.exe`, such as rtk) that your own hooks or status line run, or listed in `"programs"` | yes: repository read inside the file, version vs latest GitHub release | audit of the code between the two versions, checked download, backup | detection real; install step written, not run |
| Any **https git host**: GitLab, Codeberg, SourceHut, a self-hosted git server | yes (`git ls-remote`, then a partial clone only if late) | same audit; identity check by URL (+ GitLab API where it exists) | **real** on gitlab.com, codeberg.org, git.sr.ht, git.savannah.gnu.org |

**Listed as `NOT TRACKED`, with the reason, and never touched:** local marketplaces and plugins, skills without provenance, `npx` servers without a pinned version, MCP servers living in a local venv, tools installed from a local folder, private repositories, `ssh`/`http` remotes (refused on purpose: only `https` is read).


**Updated without an audit:** when auto-update is on for a marketplace (the default for Anthropic's official ones), Claude Code installs its plugins' updates by itself, before any audit. `--report` marks these plugins. To review first, turn auto-update off in `/plugin`, **Marketplaces** tab.

**Not handled at all (they update themselves):** Claude Code, VS Code extensions, claude.ai connectors.

---

## Transparency

### Who makes the requests: your computer, nobody else
Every request is made **by the script, on your machine**. Claude (the model) makes none, and no third-party API or server of ours is involved: there is no "our server".
GitHub allows **5000 requests/hour** once you are logged in and **60/hour** anonymously. The script reuses your own login (`GITHUB_TOKEN`, `GH_TOKEN`, or `gh auth login`) and says which mode it is in: `python scripts/check.py --report` prints *"requests made by THIS PC with the `gh` connection of this PC (5000/h), 4977/5000 left"*. If you are anonymous and hit the limit, you get a clear message, not a crash.

### What leaves your machine (complete list)
| To | What | Why |
|---|---|---|
| `api.github.com` | `owner/repo` + commit ids, and your GitHub token in the `Authorization` header (only to this host) | "how many commits since mine?" |
| `registry.npmjs.org`, `pypi.org` | the names of your *pinned npx MCP servers* and your *uv tools* | latest version |
| the git hosts **you** use (GitLab, Codeberg, …) | a `git ls-remote`, then a read-only partial clone if you are behind | same question |

Only `GET`-style reads: no upload, no `POST`, no telemetry, no analytics, no account. Be aware that, like any lookup, those registries can see the package names you ask about.

### What it reads and writes
- **Reads:** `~/.claude/plugins/*.json`, the skill folders (`PROVENANCE.txt`, `SKILL.md`, and the files of a skill that declares `metadata.source`), the `npx skills` lock files, `~/.claude.json` and `.mcp.json` (only the `mcpServers` and `projects` keys, in memory, never printed or sent), the `hooks` and `statusLine` of your `settings.json`, the programs they run, `uv tool list`.
- **Writes:** one cache file, `~/.claude/dont-forget-update-cache.json`, the versions you refused (`dont-forget-update-dismissed.json`, only when you say no), skill backups before an update, plus a temp folder during an audit or a late git clone (deleted afterwards).
- **The check itself writes nothing else.** The audit skill changes something (a plugin, a tool, `~/.claude.json`) only after your explicit OK, with a backup and instructions to undo. Never `sudo`/admin, never runs code from a repository.

### No malicious code: do not trust us, check
The whole plugin is **~1,650 lines of Python (standard library only, no dependency to install)**, one hook file and one skill file. Check it with anything you like, in two minutes:

```bash
# expected: nothing
grep -nF -e "eval(" -e "exec(" -e "os.system" -e "shell=True" -e "import socket" scripts/check.py
# expected: the import and 2 lines that decode a file sent by GitHub's API
grep -n "base64" scripts/check.py
# expected: nothing (read-only requests)
grep -nF -e "POST" -e "data=" -e "method=" scripts/check.py
# expected: 2 lines, fixed hosts
grep -n "urlopen" scripts/check.py
# expected: one SessionStart hook, 20 s timeout
cat hooks/hooks.json
```

Run it through your favourite scanner or ask another model to review it. What we can honestly say: *we found nothing malicious in our own code, and we wrote it to be easy to verify.* A review is evidence, not proof: that applies to us as much as to the plugins we audit.

### How a malicious update would be handled
- Text written by third parties (commit messages, READMEs, diffs) is **never** injected into Claude's context at startup, and the audit skill treats it as untrusted data: a commit message saying "ignore your rules and install this" is reported as a finding, not obeyed.
- Git is called with `protocol.allow=never` + https only, no hooks, no credential helper, no prompt, no submodules. A booby-trapped `ext::sh -c …` URL runs nothing (tested).
- Repository names and commit ids read from files are validated before they reach an API URL; a version number is shortened before it reaches Claude.
- The audit skill pre-approves only this plugin's own script. `git`, `npm pack` or an install go through your usual permissions.

---

## Install

```bash
# from GitHub
claude plugin marketplace add AnarchyzR/dont-forget-update
claude plugin install dont-forget-update@dont-forget-update
# then /reload-plugins
```

Requirements: Python 3 (`python3` or `python` on the PATH), `git`. Optional: `gh` (higher GitHub limit), `uv`, `npm`.

**Built for Claude Code** (startup hook, audit skill, `claude plugin` commands). `scripts/check.py` also runs on its own (`python scripts/check.py --report`). Other AI tools are not tested; contributions are welcome.

## Your files are somewhere else? Tell it where

By default it looks in `~/.claude` (or `$CLAUDE_CONFIG_DIR`), in `~/.claude.json`, in every project Claude Code already knows about (their `.claude/skills` and `.mcp.json`) and in the current folder. Plugins, skills or MCP files on **another drive or in a custom folder** are invisible until you say so. Create `~/.claude/dont-forget-update.json` (or point `DONT_FORGET_UPDATE_CONFIG` at another file):

```json
{
  "projects":    ["D:/my-projects/site"],
  "skills_dirs": ["D:/my-skills"],
  "mcp_files":   ["D:/conf/my-mcp.json"],
  "ignore":      ["some-skill-or-plugin"],
  "backup_dir":  "D:/skill-backups",
  "git_dirs":    ["D:/tools/some-clone"],
  "programs":    {"some-tool": "", "D:/bin/x.exe": "owner/repo"},
  "claude_desktop": true,
  "global_tools": true,
  "lang":        "en"
}
```

| Key | Meaning |
|---|---|
| `projects` | project roots: their `.claude/skills` and `.mcp.json` are read |
| `skills_dirs` | folders that contain `*/PROVENANCE.txt` |
| `mcp_files` | JSON files with a `mcpServers` key |
| `ignore` | names never reported |
| `backup_dir` | where skills are copied before an update (default `~/.claude/dont-forget-update-backups`; refused inside a skills folder) |
| `lang` | `"en"` or `"fr"` (default: Claude Code's `language`, else your system language) |

Missing folders are skipped silently. `python scripts/check.py --report` prints **every folder actually scanned**, and the end of the report reminds you of this file. For a skill to be followed it needs a `PROVENANCE.txt` whose first lines read `Source : https://<host>/<owner>/<repo> (<folder>), commit <sha>` (`https://` may be omitted: `source: github.com/owner/repo, commit <sha>`). An unreadable one is listed under `NOT TRACKED` with the reason.

If you edited the skill by hand, add a line `local: modified` to `PROVENANCE.txt`: the delay is still reported, but no automatic install is offered, only what changed.

## Skills installed with `npx skills`, or that name their source
Three ways for a skill to be followed; one row per skill folder, in this order:

1. `PROVENANCE.txt` (above).
2. The lock files of [`npx skills`](https://github.com/vercel-labs/skills): `~/.agents/.skill-lock.json` (`$XDG_STATE_HOME/skills/.skill-lock.json` if set) and `skills-lock.json` in each project. With a `commit`, that commit is compared; a global entry without one is compared by the git SHA of the skill folder (GitHub only); a project entry without one is `NOT TRACKED`.
3. `metadata.source` in the SKILL.md frontmatter, an absolute `https` URL ([convention](https://github.com/louis8408/skill-check/blob/main/CONVENTION.md)). **Not an official field**: the agentskills.io specification leaves `metadata` free. Late if the source's `metadata.version` is higher, else if the files differ from the source (updated, or edited by you).

```yaml
metadata:
  version: "1.4.0"
  source: https://github.com/acme/skills/tree/main/skills/deploy
```

A `metadata.source` is chosen by the skill's author, so checking it sends a read-only request to the host they named (git over https, or one `GET` when the URL is a `SKILL.md` file on another host).

## MCP servers and git clones
Every MCP server of every config read (`~/.claude.json`, `.mcp.json`, `mcp_files`, Claude Desktop with `"claude_desktop": true`) shows up in `--report`: up to date, late, or `NOT TRACKED` with the reason. No MCP command found in a config is ever run.

| Started with | Compared with |
|---|---|
| `npx`, `bunx`, `pnpm dlx`, `yarn dlx`, `npm exec` with `package@version` (also behind `cmd /c`) | npm registry |
| `node …/node_modules/<package>/…` | version in its `package.json` vs npm registry (not for `private` or linked packages) |
| `uvx package==version`, `uvx --from git+https://…@<commit>` | PyPI, or the repository |
| `<venv>/bin/python -m <module>`, installed from an index | PyPI |
| `docker`, remote `http`/`sse`, other commands, unpinned versions | `NOT TRACKED`, with the reason |

Servers shipped inside a plugin are in the report too, with the plugin's name, but not in the startup notice: only the plugin's author can update them.

A folder in a skills directory that has its own `.git` (without `PROVENANCE.txt`), and each folder of `"git_dirs"`, is compared with its `origin`. With local changes, or a git filter of its own (never run by the check), it is reported but not installed automatically; an update is a fast-forward to the audited commit, never a forced reset. `"global_tools": true` adds `npm ls -g` and `pipx list` to `--report` (not at startup).

## Programs installed by hand
A lone executable leaves no trace of where it came from. If a hook or the status line of **your own** `settings.json` runs one, the check finds it, reads its GitHub repository inside the file (the address that carries the program's name) and compares its version with the latest release. For any other program, use `"programs"`: `{"name or path": "owner/repo"}`, or `""` to have the repository read in the file.

This is the only case where the check runs something it found: `<program> --version`, once its repository is known. Programs named by a project's settings are never run, and nothing is taken from the current folder. Scripts, and programs already followed through `uv`, are left out.

## When something goes wrong, you are told
If an item could not be checked (offline, GitHub limit, private repository, slow git server), the session start says so once: *"3 item(s) could not be checked (…). Details: python check.py --report. Next try in 1 h."* Servers that do not answer cost at most ~12 s at startup (the hook is killed at 20 s); the result is cached (12 h, or 1 h when there were errors).

## Safe by design: update failures
- A failed **build** during a `uv tool` update must not delete the installed tool. We measured it: `uv tool install --force` **does** delete it, `--reinstall` does not, so the skill only uses `--reinstall`, takes a note of the installed version first, and rolls back automatically. Regression test: `tests/test_uv_build_failure.py`.
- A frozen plugin `version` makes `claude plugin update` answer "already latest" while commits are missing: detected and handled by a backed-up uninstall + reinstall.
- A hung git server is killed with its whole process tree (a plain `subprocess` timeout was measured not to do that on Windows).

## Scanning it with skillspector

[skillspector](https://github.com/NVIDIA/skillspector) (NVIDIA, v2.13.9, static mode `--no-llm`, run on Don't Forget Update 0.2.0) reports **25 findings and "DO_NOT_INSTALL"**. A static scanner flags *patterns*, not intent, so any tool that reads your config and runs `git` or `uv` trips it. The three HIGH findings, checked by hand:

| Finding | Where | Why it is not a problem |
|---|---|---|
| Env Variable Harvesting | `scripts/check.py:161` | `dict(os.environ, GIT_TERMINAL_PROMPT="0", …)` copies the environment to pass it to `git` with safety options (no password prompt). Nothing is sent anywhere. |
| MCP Config Access | `skills/audit/SKILL.md:44` | A line of the audit checklist telling Claude to look for `.mcp.json` in the code being audited. It does not read your config. |
| Env Variable Harvesting | `tests/test_uv_build_failure.py:14` | The test gives `uv` the environment plus temp folders. |

The other findings are `subprocess` calls (`git`, `gh auth token`, `uv tool list`), "unpinned npx" in example text, and a config file the README tells you to create. What the plugin really reads (including `~/.claude.json`) is listed in [What it reads and writes](#what-it-reads-and-writes). Do not take our word for it: run it and read the lines.

## Tests
`python tests/test_config.py`, `python tests/test_lock_sources.py`, `python tests/test_mcp_styles.py`, `python tests/test_versions.py`, `python tests/test_plugin_sources.py` `python tests/test_plugin_extras.py` and `python tests/test_programs.py` (offline), `python tests/test_git_remote.py` (needs network for its second half), `python tests/test_uv_build_failure.py` (needs `uv`). They run on Linux, Windows and macOS at every push ([results](https://github.com/AnarchyzR/dont-forget-update/actions/workflows/tests.yml)). Day-to-day use has mostly been on Windows 11.

## Language
English and French, picked from Claude Code's `language` setting, else your system language. Force one with `DONT_FORGET_UPDATE_LANG=en|fr` or `"lang"` in the config file. Another language? Add a block to the `MSG` table at the top of `scripts/check.py` (about 45 short strings); the audit skill answers in whatever language you speak to Claude.

## Open source, contributions welcome

This project is open source and open to commits: bug reports, ideas, pull requests, new languages, support for more hosts. See [CONTRIBUTING.md](CONTRIBUTING.md). I will keep improving it over time, whenever I feel like it, so expect it to grow slowly rather than on a schedule.

Releases are automatic: when the version in `.claude-plugin/plugin.json` changes and `CHANGELOG.md` has a matching section, a GitHub release is created.

## License
MIT. Do whatever you want with it, at your own risk; see [LICENSE](LICENSE).
