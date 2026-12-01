# Plugin "purchase-links-eu"

Generic skill: verified shopping links to trustworthy European shops, Amazon's European storefronts included, that deliver to the user's country (country taken from the context, otherwise asked).

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (listed in the `claude-skills` marketplace at the repository root).
- `commands/purchase.md`: the `/purchase` command; it triggers the skill explicitly, with an optional product and per-request options.
- `skills/purchase-links-eu/SKILL.md`: the skill (written in English so anyone can use it; Claude answers in the user's language). Kept short: details live in `references/`.
- `skills/purchase-links-eu/references/amazon.md`: Amazon's European storefronts and how to check them.
- `skills/purchase-links-eu/references/trust-check.md`: trust check for small and unknown shops.
- `skills/purchase-links-eu/references/retailers.md`: shops per country and per field, shops that block automated reading (from real tests, dated), how to find small independent shops, and national trust labels (checked online, dated).
- `README.md`: overview and installation.

## Rules
- All content is in English (see the root `CLAUDE.md`).
- Never commit personal data (address, email, order numbers…).
- Keep the skill generic: no country or user hard-coded.
- Keep `SKILL.md` short: move detail that is not needed for every answer into `references/`.
- When the shop access table or trust labels in `retailers.md` are re-checked, update their date.
- On every change to the skill, bump `version` in `plugin.json`, commit, `git push`. Users update with `/plugin marketplace update claude-skills`.
