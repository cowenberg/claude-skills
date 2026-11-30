# Repository "claude-skills"

Claude Code plugin marketplace that gathers my skills. Each plugin has its own `CLAUDE.md` with its rules: read it before changing that plugin.

## Structure
- `.claude-plugin/marketplace.json`: the `claude-skills` marketplace; lists each plugin with `source: "./plugins/<name>"`.
- `plugins/<name>/`: one plugin (`.claude-plugin/plugin.json`, `skills/<skill>/SKILL.md`, `README.md`, `CLAUDE.md`).
- `README.md`: list of plugins and installation.
- `LICENSE`: MIT license, for the whole repository.

Current plugins, all work in progress: `bambu-3mf-projet`, `purchase-links-eu`, `dev-orchestration`.

## Rules
- All repository content is written in English: documentation, descriptions, manifests, skills, script messages and comments, commit messages. This applies even when the conversation with Claude is in another language.
- Never commit personal data (name, email, account IDs, IP addresses, keys, serial numbers).
- Commit with the GitHub identity `cowenberg` and its noreply address, never the personal email.

## Working on the repository (branches and worktrees)
Several Claude sessions work on this repository at the same time, one per plugin. To keep them apart:
- Work on a branch named `<plugin>/<topic>` (e.g. `bambu-3mf-projet/multi-parts`), or `repo/<topic>` for repository-wide changes. Never create a branch named just `<plugin>`: git would then refuse every `<plugin>/<topic>` branch.
- Prefer a git worktree per branch, next to the main checkout: `git worktree add -b <plugin>/<topic> ../claude-skills-<topic> origin/main`.
- Never commit directly on `main`. Push the branch; merge it into `main` only when the user asks.
- Stage only your own files (never `git add -A`); never commit, stash or reset another session's changes, in the main checkout or elsewhere.
- At the end of the work session, leave everything clean: everything pushed or merged, `git worktree remove ../claude-skills-<topic>`, `git worktree prune`, the branch deleted once merged (locally and on GitHub), and no leftover `__pycache__`, scratch files, zips or temporary folders. Check with `git worktree list` and `git branch -a`. If something cannot be cleaned (work not merged yet), tell the user.

## Adding a plugin
1. Create `plugins/<name>/` with `.claude-plugin/plugin.json` (name, version 1.0.0, description, author, repository, license) and `skills/<name>/SKILL.md`.
2. Add it to `plugins` in `.claude-plugin/marketplace.json` with `"source": "./plugins/<name>"`.
3. Add it to the table in `README.md`.

## Publishing an update
1. Follow the procedure in the plugin's own `CLAUDE.md` (content, checks, `version` in its `plugin.json`).
2. On the work branch (see above): stage your files, commit with a clear message, push the branch, and merge into `main` when the user asks.
3. Users get the update with `/plugin marketplace update claude-skills`.
