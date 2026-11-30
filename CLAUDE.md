# Repository "claude-skills"

Claude Code plugin marketplace that gathers my skills. Each plugin has its own `CLAUDE.md` with its rules: read it before changing that plugin.

## Structure
- `.claude-plugin/marketplace.json`: the `claude-skills` marketplace; lists each plugin with `source: "./plugins/<name>"`.
- `plugins/<name>/`: one plugin (`.claude-plugin/plugin.json`, `skills/<skill>/SKILL.md`, `README.md`, `CLAUDE.md`).
- `README.md`: list of plugins and installation.
- `LICENSE`: MIT license, for the whole repository.

Current plugins, all work in progress: `bambu-3mf-projet`, `liens-achat-europe`, `dev-orchestration`.

## Rules
- All repository content is written in English: documentation, descriptions, manifests, skills, script messages and comments, commit messages. This applies even when the conversation with Claude is in another language.
- Never commit personal data (name, email, account IDs, IP addresses, keys, serial numbers).
- Commit with the GitHub identity `cowenberg` and its noreply address, never the personal email.

## Adding a plugin
1. Create `plugins/<name>/` with `.claude-plugin/plugin.json` (name, version 1.0.0, description, author, repository, license) and `skills/<name>/SKILL.md`.
2. Add it to `plugins` in `.claude-plugin/marketplace.json` with `"source": "./plugins/<name>"`.
3. Add it to the table in `README.md`.

## Publishing an update
1. Follow the procedure in the plugin's own `CLAUDE.md` (content, checks, `version` in its `plugin.json`).
2. `git add`, commit with a clear message, then `git push`.
3. Users get the update with `/plugin marketplace update claude-skills`.
