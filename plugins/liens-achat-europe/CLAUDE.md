# Plugin "liens-achat-europe"

Generic skill: verified shopping links to trustworthy European shops, Amazon's European storefronts included, that deliver to the user's country (country taken from the context, otherwise asked).

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (listed in the `claude-skills` marketplace at the repository root).
- `skills/liens-achat-europe/SKILL.md`: the skill (written in English so anyone can use it; Claude answers in the user's language). Section 4 covers Amazon's European storefronts.
- `skills/liens-achat-europe/references/retailers.md`: well-known shops per country and per field, how to find small independent shops, and national trust labels (a starting point, to be confirmed by search).
- `README.md`: overview and installation.

## Rules
- All content is in English (see the root `CLAUDE.md`).
- Never commit personal data (address, email, order numbers…).
- Keep the skill generic: no country or user hard-coded.
- On every change to the skill, bump `version` in `plugin.json`, commit, `git push`. Users update with `/plugin marketplace update claude-skills`.
