<p align="center"><img src="assets/banner.svg" alt="Don't Forget Update : un cerveau endormi qui oublie ses mises à jour" width="100%"></p>

# Don't Forget Update

**Un plugin Claude Code qui retient tes mises à jour à ta place, puis lit le diff avant que tu les acceptes.**

Plugins, skills, serveurs MCP et outils en ligne de commande vieillissent sans prévenir. Au démarrage d'une session, *Don't Forget Update* compare tout ce que tu as installé à sa source d'origine. S'il y a du retard, il le dit, sans rien demander (les sessions sans personne ne sont pas détournées). `/dont-forget-update:audit` lance l'audit du diff à la recherche de code malveillant. Rien n'est jamais installé sans ton accord explicite.

[English](README.md) · [Français](README.fr.md)

---

## Pourquoi ce plugin

J'ai cherché quelque chose de ce genre et je n'ai rien trouvé, à part Claude Code qui met à jour ses propres plugins tout seul. Mais les plugins, skills, serveurs MCP et outils viennent de multiples dépôts GitHub, et personne n'a envie d'aller vérifier à la main si chacun a une mise à jour. Ce plugin le fait pour n'importe quel dépôt GitHub (et d'autres hébergeurs git) : simple, rapide, et il lit le diff avant que tu acceptes quoi que ce soit.

## Voir comment ça marche

Une vraie exécution, sur une configuration de démonstration avec des données génériques (copiée d'une vraie exécution, ici **sans** connexion GitHub pour montrer la limite anonyme ; `~` = dossier personnel ; lignes longues coupées, listes de commits réduites à 3 lignes).

**1. Début de session** (une ligne dans le chat, rien du tout si tout est à jour) :

```text
Don't forget update a détecté 3 mises à jour disponibles :
  1) ui-ux-pro-max (plugin, 65 commits depuis ta version)
  2) inkscape-helper (skill, 31 commits depuis ta version)
  3) @playwright/mcp (npm-mcp, 0.0.84 → 0.0.87).
Voir : /dont-forget-update:audit · Refuser cette version : /dont-forget-update:audit non
```

**2. `python scripts/check.py --report`** (ce qu'il voit, et pourquoi) :

```text
RETARD     plugin ui-ux-pro-max@ui-ux-pro-max-skill — 65 commit(s)
           · fix(design-system): use Optional[str] for Python 3.9 compatibility (#654)
           · docs(zh): sync MiniMax Code and preview --ui-direction docs with README (#653)
           · docs(skill): add reference TOCs, direct SKILL.md links, and explicit search conditio…
           · …
A JOUR     skill deslop — 2 commits ailleurs dans le dépôt, rien dans skills/frontend-design
RETARD     skill inkscape-helper — 31 commit(s)
           · ci: fix windows tests
           · Updating extensions and tests to use 1.5 page format: - CGM importer - docinfo - gui…
           · Updating page definitions for Inkscape 1.5 compatibility
           · …
RETARD     npm-mcp @playwright/mcp — 0.0.84 → 0.0.87
NON SUIVI skill my-own-skill : sans PROVENANCE.txt (local ou source inconnue)

GitHub : requêtes faites par CE PC sans connexion GitHub (limite anonyme : 60 requêtes/h) ; il en
  reste 50/60 cette heure.

Dossiers analysés :
  config Claude : ~/.claude  ·  MCP : ~/.claude/.claude.json
  projet : ~/my-project
  skills : ~/.claude/skills
  fichier de config dont-forget-update : ~/.claude/dont-forget-update.json (absent ou vide)
  Des éléments ailleurs ? Ajoute leurs dossiers dans ce fichier : voir l'en-tête de check.py / le
  README.

3 en retard, 0 erreur(s), 4 vérifiés.
```

**3. Tu réponds *Oui* :** le skill `/dont-forget-update:audit` clone le diff dans un dossier temporaire (en lecture, jamais exécuté), vérifie l'identité du dépôt, puis cherche les nouveaux hooks, serveurs MCP, appels réseau, obfuscation, accès aux secrets et consignes cachées. Exemple, tiré d'un vrai audit sur un plugin public (environ 285 fichiers, 65 commits) :

| Contrôle | Résultat |
|---|---|
| Identité du dépôt | même dépôt que celui installé, pas un fork, pas archivé, compte d'organisation, 162 000 étoiles |
| Hooks / serveurs MCP ajoutés | aucun |
| Nouvelles cibles réseau dans le code | 1, optionnelle (`api.uberllm.dev`, fournisseur de génération de logos avec sa propre clé) |
| Exécution dynamique / obfuscation | aucune (les nouveaux `subprocess` sont dans des tests, plus un appel `npx` filtré) |
| Binaires, permissions, consignes cachées | aucun |
| **Verdict** | **RAS, rien de suspect** ; il demande *Installer ? / Pas maintenant / Voir le diff complet* |

---

## Ce qu'il peut mettre à jour

| Source | Détecté | Audit + mise à jour | Testé |
|---|---|---|---|
| Plugin d'une marketplace GitHub ou git en https, dans son dépôt ou dans un autre, toutes portées (user / project / local) | oui | oui ; si le plugin fige sa `version`, repli désinstaller + réinstaller | **réel**, config isolée (ancien commit simulé) |
| Plugin du catalogue Anthropic | oui (commit installé vs commit validé par Anthropic) | `claude plugin update` | détection réelle ; un vrai plugin en retard non exercé |
| Skill avec un `PROVENANCE.txt` (copies partielles : seul ton dossier est comparé) | oui | diff contre tes modifications locales, copie seulement les fichiers que tu as gardés | détection réelle ; copie écrite mais pas exécutée |
| Outil `uv tool` depuis PyPI | oui | `uv tool install --reinstall paquet==nouvelle` + retour arrière automatique | **réel**, dossier d'outils isolé |
| Outil `uv tool` depuis un commit git | oui | `uv tool install --reinstall git+…@head` | détection réelle ; échec de compilation prouvé sans danger (voir plus bas) |
| Serveur MCP lancé par `npx paquet@version` | oui | audit par diff `npm pack` ; modifie la version épinglée | audit réel ; modification du JSON non exécutée |
| Programme installé à la main (un simple `.exe`, comme rtk) lancé par tes propres hooks ou ta barre d'état, ou listé dans `"programs"` | oui : dépôt lu dans le fichier, version comparée à la dernière publiée sur GitHub | audit du code entre les deux versions, téléchargement contrôlé, sauvegarde | détection réelle ; installation écrite mais pas exécutée |
| Tout **hébergeur git en https** : GitLab, Codeberg, SourceHut, serveur git perso | oui (`git ls-remote`, puis clone partiel seulement si en retard) | même audit ; identité vérifiée par l'URL (+ API GitLab quand elle existe) | **réel** sur gitlab.com, codeberg.org, git.sr.ht, git.savannah.gnu.org |

**Listés `NON SUIVI` avec la raison, et jamais touchés :** marketplaces et plugins locaux, skills sans provenance, serveurs `npx` sans version épinglée, serveurs MCP dans un venv local, outils installés depuis un dossier local, dépôts privés, remotes `ssh`/`http` (refusés volontairement : seul `https` est lu).


**Mis à jour sans audit :** quand la mise à jour automatique est active pour une marketplace (c'est le réglage par défaut pour celles d'Anthropic), Claude Code installe seul les mises à jour de ses plugins, avant tout audit. `--report` signale ces plugins. Pour relire d'abord, désactive-la dans `/plugin`, onglet **Marketplaces**.

**Pas du tout gérés (ils se mettent à jour seuls) :** Claude Code, extensions VS Code, connecteurs claude.ai.

---

## Transparence

### Qui fait les requêtes : ton ordinateur, personne d'autre
Toutes les requêtes sont faites **par le script, sur ta machine**. Claude (le modèle) n'en fait aucune, et aucune API tierce ni aucun serveur à nous n'est impliqué : il n'y a pas de « notre serveur ».
GitHub autorise **5000 requêtes/heure** une fois connecté et **60/heure** en anonyme. Le script réutilise ta propre connexion (`GITHUB_TOKEN`, `GH_TOKEN` ou `gh auth login`) et dit dans quel mode il est : `python scripts/check.py --report` affiche *« requêtes faites par CE PC avec la connexion `gh` de ce PC (5000 requêtes/h) ; il en reste 4977/5000 »*. En anonyme, si la limite est atteinte, tu as un message clair, pas un plantage.

### Ce qui sort de ta machine (liste complète)
| Vers | Quoi | Pourquoi |
|---|---|---|
| `api.github.com` | `owner/repo` + identifiants de commits, et ton jeton GitHub dans l'en-tête `Authorization` (uniquement vers cet hôte) | « combien de commits depuis le mien ? » |
| `registry.npmjs.org`, `pypi.org` | les noms de tes *serveurs MCP npx épinglés* et de tes *outils uv* | dernière version |
| les hébergeurs git que **tu** utilises (GitLab, Codeberg…) | un `git ls-remote`, puis un clone partiel en lecture seule si tu es en retard | même question |

Uniquement des lectures de type `GET` : aucun envoi, aucun `POST`, aucune télémétrie, aucune statistique, aucun compte. À savoir : comme toute recherche, ces registres voient les noms de paquets que tu interroges.

### Ce qu'il lit et ce qu'il écrit
- **Lit :** `~/.claude/plugins/*.json`, les dossiers de skills (`PROVENANCE.txt`, `SKILL.md`, et les fichiers d'un skill qui déclare `metadata.source`), les fichiers lock de `npx skills`, `~/.claude.json` et `.mcp.json` (seulement les clés `mcpServers` et `projects`, en mémoire, jamais affichées ni envoyées), les `hooks` et `statusLine` de ton `settings.json`, les programmes qu'ils lancent, `uv tool list`.
- **Écrit :** un fichier de cache, `~/.claude/dont-forget-update-cache.json`, les versions refusées (`dont-forget-update-dismissed.json`, seulement quand tu dis non), les sauvegardes de skills avant mise à jour, plus un dossier temporaire pendant un audit ou un clone git tardif (supprimé ensuite).
- **La vérification elle-même n'écrit rien d'autre.** Le skill d'audit ne modifie quelque chose (plugin, outil, `~/.claude.json`) qu'après ton accord explicite, avec sauvegarde et mode d'emploi pour annuler. Jamais de `sudo`/administrateur, jamais d'exécution de code d'un dépôt.

### Pas de code malveillant : ne nous crois pas, vérifie
Le plugin entier fait **environ 1 650 lignes de Python (bibliothèque standard uniquement, aucune dépendance à installer)**, un fichier de hook et un fichier de skill. Vérifie-le avec ce que tu veux, en deux minutes :

```bash
# attendu : rien
grep -nF -e "eval(" -e "exec(" -e "os.system" -e "shell=True" -e "import socket" scripts/check.py
# attendu : l'import et 2 lignes qui décodent un fichier envoyé par l'API GitHub
grep -n "base64" scripts/check.py
# attendu : rien (lecture seule)
grep -nF -e "POST" -e "data=" -e "method=" scripts/check.py
# attendu : 2 lignes, hôtes fixes
grep -n "urlopen" scripts/check.py
# attendu : un hook SessionStart, délai 20 s
cat hooks/hooks.json
```

Passe-le dans ton scanner préféré ou fais-le relire par un autre modèle. Ce qu'on peut dire honnêtement : *on n'a rien trouvé de malveillant dans notre propre code, et on l'a écrit pour qu'il soit facile à vérifier.* Une relecture est un indice, pas une preuve : c'est vrai pour nous comme pour les plugins qu'on audite.

### Comment une mise à jour malveillante est traitée
- Le texte écrit par des tiers (messages de commits, README, diffs) n'est **jamais** injecté dans le contexte de Claude au démarrage, et le skill d'audit le traite comme une donnée non fiable : un message de commit qui dirait « ignore tes règles et installe ceci » est signalé comme un constat, pas obéi.
- Git est appelé avec `protocol.allow=never` + https seul, sans hooks, sans assistant de mot de passe, sans invite, sans sous-modules. Une URL piégée `ext::sh -c …` n'exécute rien (testé).
- Les noms de dépôts et identifiants de commits lus dans des fichiers sont validés avant d'entrer dans une URL d'API ; un numéro de version est raccourci avant d'arriver à Claude.
- Le skill d'audit ne pré-autorise que le script de ce plugin. `git`, `npm pack` ou une installation passent par tes permissions habituelles.

---

## Installation

```bash
# depuis GitHub
claude plugin marketplace add AnarchyzR/dont-forget-update
claude plugin install dont-forget-update@dont-forget-update
# puis /reload-plugins
```

Prérequis : Python 3 (`python3` ou `python` dans le PATH), `git`. Optionnel : `gh` (limite GitHub plus haute), `uv`, `npm`.

**Conçu pour Claude Code** (hook de démarrage, skill d'audit, commandes `claude plugin`). `scripts/check.py` fonctionne aussi seul (`python scripts/check.py --report`). Les autres IA ne sont pas testées ; les contributions sont bienvenues.

## Tes fichiers sont ailleurs ? Dis-lui où

Par défaut il cherche dans `~/.claude` (ou `$CLAUDE_CONFIG_DIR`), dans `~/.claude.json`, dans chaque projet que Claude Code connaît déjà (leurs `.claude/skills` et `.mcp.json`) et dans le dossier courant. Des plugins, skills ou fichiers MCP sur **un autre disque ou dans un dossier perso** restent invisibles tant que tu ne le dis pas. Crée `~/.claude/dont-forget-update.json` (ou pointe `DONT_FORGET_UPDATE_CONFIG` vers un autre fichier) :

```json
{
  "projects":    ["D:/mes-projets/site"],
  "skills_dirs": ["D:/mes-skills"],
  "mcp_files":   ["D:/conf/mes-mcp.json"],
  "ignore":      ["nom-du-skill-ou-plugin"],
  "backup_dir":  "D:/sauvegardes-skills",
  "git_dirs":    ["D:/mes-outils/un-clone"],
  "programs":    {"un-outil": "", "D:/bin/x.exe": "owner/repo"},
  "claude_desktop": true,
  "global_tools": true,
  "lang":        "fr"
}
```

| Clé | Sens |
|---|---|
| `projects` | racines de projets : leurs `.claude/skills` et `.mcp.json` sont lus |
| `skills_dirs` | dossiers qui contiennent des `*/PROVENANCE.txt` |
| `mcp_files` | fichiers JSON avec une clé `mcpServers` |
| `ignore` | noms à ne jamais signaler |
| `backup_dir` | où les skills sont copiés avant une mise à jour (défaut `~/.claude/dont-forget-update-backups` ; refusé dans un dossier de skills) |
| `lang` | `"en"` ou `"fr"` (défaut : le `language` de Claude Code, sinon la langue du système) |

Un dossier absent est ignoré sans erreur. `python scripts/check.py --report` affiche **chaque dossier réellement analysé**, et la fin du rapport te rappelle ce fichier. Pour qu'un skill soit suivi, il lui faut un `PROVENANCE.txt` dont les premières lignes disent `Source : https://<hébergeur>/<propriétaire>/<dépôt> (<dossier>), commit <sha>` (`https://` est facultatif : `source: github.com/owner/repo, commit <sha>`). Un fichier illisible est listé `NON SUIVI` avec la raison.

Si tu as modifié le skill à la main, ajoute une ligne `local: modifié` dans `PROVENANCE.txt` : le retard est toujours signalé, mais aucune installation automatique n'est proposée, seulement ce qui a changé.

## Skills installés avec `npx skills`, ou qui déclarent leur source
Trois façons de suivre un skill ; une seule ligne par dossier de skill, dans cet ordre :

1. `PROVENANCE.txt` (ci-dessus).
2. Les fichiers lock de [`npx skills`](https://github.com/vercel-labs/skills) : `~/.agents/.skill-lock.json` (`$XDG_STATE_HOME/skills/.skill-lock.json` s'il est défini) et `skills-lock.json` dans chaque projet. Avec un `commit`, c'est ce commit qui est comparé ; une entrée globale sans commit est comparée par le SHA git du dossier du skill (GitHub seulement) ; une entrée de projet sans commit est `NON SUIVI`.
3. `metadata.source` dans le frontmatter de SKILL.md, une URL `https` absolue ([convention](https://github.com/louis8408/skill-check/blob/main/CONVENTION.md)). **Ce n'est pas un champ officiel** : la spécification agentskills.io laisse `metadata` libre. En retard si la `metadata.version` de la source est plus haute, sinon si les fichiers diffèrent de la source (mis à jour, ou modifiés par toi).

```yaml
metadata:
  version: "1.4.0"
  source: https://github.com/acme/skills/tree/main/skills/deploy
```

Un `metadata.source` est choisi par l'auteur du skill : le vérifier envoie donc une requête en lecture à l'hébergeur qu'il a nommé (git en https, ou un seul `GET` quand l'URL est un fichier `SKILL.md` sur un autre hôte).

## Serveurs MCP et clones git
Chaque serveur MCP de chaque config lue (`~/.claude.json`, `.mcp.json`, `mcp_files`, Claude Desktop avec `"claude_desktop": true`) apparaît dans `--report` : à jour, en retard, ou `NON SUIVI` avec la raison. Aucune commande MCP trouvée dans une config n'est exécutée.

| Lancé avec | Comparé à |
|---|---|
| `npx`, `bunx`, `pnpm dlx`, `yarn dlx`, `npm exec` avec `paquet@version` (aussi derrière `cmd /c`) | registre npm |
| `node …/node_modules/<paquet>/…` | version de son `package.json` contre le registre npm (pas les paquets `private` ou liés) |
| `uvx paquet==version`, `uvx --from git+https://…@<commit>` | PyPI, ou le dépôt |
| `<venv>/bin/python -m <module>`, installé depuis un index | PyPI |
| `docker`, serveur distant `http`/`sse`, autres commandes, versions non épinglées | `NON SUIVI`, avec la raison |

Les serveurs livrés dans un plugin sont aussi dans le rapport, avec le nom du plugin, mais pas dans l'annonce au démarrage : seul l'auteur du plugin peut les mettre à jour.

Un dossier d'un répertoire de skills qui a son propre `.git` (sans `PROVENANCE.txt`), et chaque dossier de `"git_dirs"`, est comparé à son `origin`. Avec des changements locaux, ou un filtre git à lui (jamais exécuté par la vérification), il est signalé mais pas installé automatiquement ; une mise à jour est une avance rapide jusqu'au commit audité, jamais un reset forcé. `"global_tools": true` ajoute `npm ls -g` et `pipx list` à `--report` (pas au démarrage).

## Programmes installés à la main
Un exécutable seul ne garde aucune trace de son origine. Si un hook ou la barre d'état de **ton propre** `settings.json` en lance un, la vérification le trouve, lit son dépôt GitHub dans le fichier (l'adresse qui porte le nom du programme) et compare sa version à la dernière publiée. Pour un autre programme, utilise `"programs"` : `{"nom ou chemin": "owner/repo"}`, ou `""` pour que le dépôt soit lu dans le fichier.

C'est le seul cas où la vérification lance quelque chose qu'elle a trouvé : `<programme> --version`, une fois son dépôt connu. Les programmes nommés par les réglages d'un projet ne sont jamais lancés, et rien n'est pris dans le dossier courant. Les scripts, et les programmes déjà suivis par `uv`, sont laissés de côté.

## Quand quelque chose ne va pas, tu es prévenu
Si un élément n'a pas pu être vérifié (hors ligne, limite GitHub, dépôt privé, serveur git lent), le début de session le dit une fois : *« 3 élément(s) n'ont pas pu être vérifiés (…). Détail : python check.py --report. Nouvel essai dans 1 h. »* Des serveurs qui ne répondent pas coûtent au plus ~12 s au démarrage (le hook est tué à 20 s) ; le résultat est mis en cache (12 h, ou 1 h s'il y a eu des erreurs).

## Sûr par conception : les échecs de mise à jour
- Un échec de **compilation** pendant la mise à jour d'un `uv tool` ne doit pas supprimer l'outil installé. On l'a mesuré : `uv tool install --force` **le supprime**, `--reinstall` non ; le skill n'utilise donc que `--reinstall`, note d'abord la version installée et fait un retour arrière automatique. Test de non-régression : `tests/test_uv_build_failure.py`.
- Une `version` de plugin figée fait répondre « déjà à jour » à `claude plugin update` alors qu'il manque des commits : détecté et géré par une désinstallation + réinstallation sauvegardée.
- Un serveur git bloqué est tué avec tout son arbre de processus (un simple délai `subprocess` ne le faisait pas sous Windows : mesuré).

## L'analyser avec skillspector

[skillspector](https://github.com/NVIDIA/skillspector) (NVIDIA, v2.13.9, mode statique `--no-llm`, lancé sur Don't Forget Update 0.2.0) remonte **25 alertes et « DO_NOT_INSTALL »**. Un scanner statique repère des *motifs*, pas des intentions : tout outil qui lit ta config et lance `git` ou `uv` le déclenche. Les trois alertes HAUTES, vérifiées à la main :

| Alerte | Où | Pourquoi ce n'est pas un problème |
|---|---|---|
| Env Variable Harvesting | `scripts/check.py:161` | `dict(os.environ, GIT_TERMINAL_PROMPT="0", …)` copie l'environnement pour le donner à `git` avec des options de sécurité (pas de demande de mot de passe). Rien n'est envoyé. |
| MCP Config Access | `skills/audit/SKILL.md:44` | Une ligne de la liste d'audit qui dit à Claude de chercher `.mcp.json` dans le code audité. Elle ne lit pas ta config. |
| Env Variable Harvesting | `tests/test_uv_build_failure.py:14` | Le test donne à `uv` l'environnement plus des dossiers temporaires. |

Les autres alertes sont des appels `subprocess` (`git`, `gh auth token`, `uv tool list`), des « npx sans version » dans des exemples, et un fichier de config que le README t'invite à créer. Ce que le plugin lit vraiment (dont `~/.claude.json`) est listé dans [Ce qu'il lit et ce qu'il écrit](#ce-quil-lit-et-ce-quil-écrit). Ne nous crois pas sur parole : lance-le et lis les lignes.

## Tests
`python tests/test_config.py`, `python tests/test_lock_sources.py`, `python tests/test_mcp_styles.py`, `python tests/test_versions.py`, `python tests/test_plugin_sources.py` `python tests/test_plugin_extras.py` et `python tests/test_programs.py` (hors ligne), `python tests/test_git_remote.py` (réseau pour sa seconde moitié), `python tests/test_uv_build_failure.py` (demande `uv`). Ils tournent sous Linux, Windows et macOS à chaque envoi ([résultats](https://github.com/AnarchyzR/dont-forget-update/actions/workflows/tests.yml)). L'usage quotidien s'est surtout fait sous Windows 11.

## Langue
Anglais et français, choisis d'après le réglage `language` de Claude Code, sinon la langue du système. Pour forcer : `DONT_FORGET_UPDATE_LANG=en|fr` ou `"lang"` dans le fichier de config. Une autre langue ? Ajoute un bloc à la table `MSG` en haut de `scripts/check.py` (une quarantaine de phrases courtes) ; le skill d'audit répond dans la langue que tu parles à Claude.

## Open source, contributions bienvenues

Le projet est open source et ouvert aux commits : rapports de bugs, idées, pull requests, nouvelles langues, prise en charge d'autres hébergeurs. Voir [CONTRIBUTING.md](CONTRIBUTING.md). Je continuerai à l'améliorer avec le temps, quand l'envie me prendra : il évoluera doucement, sans calendrier.

Les releases sont automatiques : quand la version de `.claude-plugin/plugin.json` change et que `CHANGELOG.md` a la section correspondante, une release GitHub est créée.

## Licence
MIT. Fais-en ce que tu veux, à tes risques ; voir [LICENSE](LICENSE).
