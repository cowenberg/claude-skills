# Repository "claude-skills"

Claude Code plugin marketplace that gathers my skills. Each plugin has its own `CLAUDE.md` with its rules: read it before changing that plugin.

## Structure
- `.claude-plugin/marketplace.json`: the `claude-skills` marketplace; lists each plugin with `source: "./plugins/<name>"`. `allowCrossMarketplaceDependenciesOn` lists the other marketplaces whose plugins ours may declare as dependencies (`claude-plugins-official`: dev-orchestration depends on `frontend-design`).
- `plugins/<name>/`: one plugin (`.claude-plugin/plugin.json`, `skills/<skill>/SKILL.md`, `README.md`, `CLAUDE.md`).
- `README.md`: list of plugins and installation.
- `LICENSE`: MIT license, for the whole repository.

Current plugins, all work in progress: `make-3d`, `purchase-links`, `dev-orchestration`.

## Rules
- All repository content is written in English: documentation, descriptions, manifests, skills, script messages and comments, commit messages. This applies even when the conversation with Claude is in another language.
- Never commit personal data (name, email, account IDs, IP addresses, keys, serial numbers).
- Commit with the GitHub identity `cowenberg` and its noreply address, never the personal email.
- Every file added must have a purpose: used by a plugin (skill, script, template, manifest), by its tests, or by the documentation. Anything else is removed, not committed: tool output (`result.json`, `.gcode`, `__pycache__`…), scratch and test files, zips, backups, leftover folders. This applies to the repository and to the working folders around it (main checkout, worktrees). A tracked file that has lost its purpose is removed too. Output produced by a test or a check (sliced files, reports, generated samples) is cleaned up as soon as it has served its purpose: tests write it to a temporary folder they delete themselves, and anything produced by hand for a check is deleted once the result has been read. A file left by another session that may still be in use: ask the user before removing it.

## Working on the repository (branches and worktrees)
Several Claude sessions may work on this repository at the same time, one per plugin. To keep them apart:
- At the start of the session, bring the local copy up to date with `main`: `git fetch --prune`, then fast-forward the main checkout (`git pull --ff-only`). Untracked files left by other sessions do not block it; if the fast-forward is refused, tell the user instead of forcing it. Create new worktrees from `origin/main`; in a worktree that already exists, rebase its branch on `origin/main`.
- Work on a branch named `<plugin>/<topic>` (e.g. `make-3d/multi-parts`), or `repo/<topic>` for repository-wide changes. Never create a branch named just `<plugin>`: git would then refuse every `<plugin>/<topic>` branch.
- One plugin per branch: a branch (and its worktree, if any) changes only the files of one plugin, under `plugins/<plugin>/`, plus, when needed, that plugin's own entry in `.claude-plugin/marketplace.json` and its row in the root `README.md`. Repository-wide files (root `CLAUDE.md`, the rest of `README.md`, `LICENSE`…) go on a separate `repo/<topic>` branch that touches no plugin.
- A branch is enough; a worktree is needed only in some cases. The main checkout stays on `main` between sessions, and every session that uses it sees the same files, so switching it to another branch changes the files under any other session working there.
  - **Branch in the main checkout** when no other session is using it: `git status` shows it on `main` with no changes and no untracked files. `git switch -c <plugin>/<topic>`, work, and switch back to `main` at the end of the session.
  - **Worktree** (`git worktree add -b <plugin>/<topic> ../claude-skills-<topic> origin/main`) when another session may be using the main checkout (it is on another branch, or has changes or untracked files that are not yours), when the user runs several sessions at the same time, or when the work must stay set aside while something else is done in the main checkout.
  - When unsure, use a worktree: it costs one folder, and the cleanup below removes it.
- Never commit directly on `main`. Push the branch, then merge it into `main` directly when there is no conflict: rebase the branch on the latest `origin/main`, run the plugin's tests if it has any, and fast-forward `main` to it. If the rebase has conflicts, stop and ask the user.
- Stage only your own files (never `git add -A`); never commit, stash or reset another session's changes, in the main checkout or elsewhere.
- At the end of the work session, leave everything clean: everything pushed or merged, the main checkout back on an up-to-date `main`, the worktree removed if one was used (`git worktree remove ../claude-skills-<topic>`, `git worktree prune`; on Windows, leave the worktree folder before removing it), the branch deleted once merged (locally and on GitHub), and no leftover `__pycache__`, scratch files, zips or temporary folders. Check with `git worktree list` and `git branch -a`. If something cannot be cleaned (work not merged yet), tell the user.

## Adding a plugin
1. Create `plugins/<name>/` with `.claude-plugin/plugin.json` (name, version 1.0.0, description, author, repository, license) and `skills/<name>/SKILL.md`.
2. Add it to `plugins` in `.claude-plugin/marketplace.json` with `"source": "./plugins/<name>"`.
3. Add it to the table in `README.md`.

## Publishing an update
1. Follow the procedure in the plugin's own `CLAUDE.md` (content, checks, `version` in its `plugin.json`).
2. On the work branch (see above): stage your files, commit with a clear message, push the branch, and merge into `main` when the user asks.
3. Users get the update with `/plugin marketplace update claude-skills`.
