# claude-skills

My skills for Claude, published as a Claude Code plugin marketplace.

## Plugins
| Plugin | Description |
|---|---|
| [bambu-3mf-projet](plugins/bambu-3mf-projet) | **Work in progress.** Delivers a 3D-printable part as a ready-to-print Bambu Studio project (.3mf), already configured for a Bambu Lab A1, instead of a bare STL. |
| [purchase-links-eu](plugins/purchase-links-eu) | **Work in progress.** Whenever Claude recommends a product, gives verified links (5 by default) to trustworthy European shops (Amazon's European storefronts included) that deliver to your country, with a comparison of price + shipping cost. Command: `/purchase`. |
| [dev-orchestration](plugins/dev-orchestration) | **Work in progress.** Manual commands `/full-team` and `/small-team`; Windows only for now. Organizes any software project as a team of specialized subagents (spec-critic, bdd, reviewer, frontend, backend) coordinated by the main session, with Clean Code limits, BDD, differential tests, performance budgets, a task registry, enforcement hooks and CI. |

## Installation (Claude Code)
```
/plugin marketplace add cowenberg/claude-skills
/plugin install bambu-3mf-projet@claude-skills
/plugin install purchase-links-eu@claude-skills
/plugin install dev-orchestration@claude-skills
```

## Updating (Claude Code)
Refreshing the marketplace only fetches the latest plugin list and versions; installed plugins are updated separately.

**From a terminal**
```
claude plugin marketplace update claude-skills
claude plugin update bambu-3mf-projet@claude-skills
claude plugin update purchase-links-eu@claude-skills
claude plugin update dev-orchestration@claude-skills
```
Update only the plugins you installed. `claude plugin list` shows them with their versions.

**Inside a Claude Code session**
```
/plugin marketplace update claude-skills
```
Then, to update the installed plugins: run `/plugin`, open the **Marketplaces** tab, select `claude-skills` and choose **Update marketplace** (this also updates the plugins installed from it). To update a single plugin, open the **Installed** tab, select the plugin and choose **Update now**.

**Applying the update**: run `/reload-plugins` in a running session, or start a new session.

**Automatic updates**: off by default for third-party marketplaces such as this one. To turn them on, run `/plugin`, open the **Marketplaces** tab, select `claude-skills` and enable auto-update. Claude Code then checks for updates in the background during interactive sessions.

## Installation (claude.ai / Claude app)
Add the `cowenberg/claude-skills` marketplace in claude.ai's plugin settings, then install the plugins you want from it. There is nothing to upload: claude.ai updates the installed plugins from the marketplace once a new version is published on `main`.

## License
MIT, see [LICENSE](LICENSE).
