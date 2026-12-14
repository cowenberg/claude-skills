# Plugin "purchase-links"

Generic skill: verified shopping links to trustworthy shops in the user's region (continent / delivery country), Amazon's storefronts included, run only on request (`/purchase` or an explicit "where can I buy this?"). The region is asked before searching unless it is given (request, conversation or the user's instructions). Called `liens-achat-europe` before 5.0.0 and `purchase-links-eu` before 7.0.0.

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (listed in the `claude-skills` marketplace at the repository root).
- `commands/purchase.md`: the `/purchase` command; it triggers the skill explicitly, with an optional product and per-request options.
- `skills/purchase-links/SKILL.md`: the skill (written in English so anyone can use it; Claude answers in the user's language). Kept short: details live in `references/`.
- `skills/purchase-links/references/amazon.md`: Amazon's storefronts (Europe in detail, other regions listed) and how to check them.
- `skills/purchase-links/references/trust-check.md`: trust check for small and unknown shops.
- `skills/purchase-links/references/promo-codes.md`: promo codes: sources, validity rules, listing format.
- `skills/purchase-links/references/retailers.md`: Europe only for now: shops per country and per field, shops that block automated reading (from real tests, dated), how to find small independent shops, and national trust labels (checked online, dated).
- `README.md`: overview and installation.

## Rules
- All content is in English (see the root `CLAUDE.md`).
- Never commit personal data (address, email, order numbers…).
- Keep the skill generic: no country or user hard-coded.
- Keep `SKILL.md` short: move detail that is not needed for every answer into `references/`.
- When the shop access table or trust labels in `retailers.md` are re-checked, update their date.
- On every change to the skill, bump `version` in `plugin.json`, commit, `git push`. Users update with `/plugin marketplace update claude-skills`.
