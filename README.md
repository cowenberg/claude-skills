# claude-skills

My skills for Claude, published as a Claude Code plugin marketplace.

## Plugins
| Plugin | Description |
|---|---|
| [make-3d](plugins/make-3d) | **Work in progress.** Whenever you ask for a 3D model, delivers a ready-to-print Bambu Studio project (.3mf) configured for a Bambu Lab A1 (one part, several copies, or several parts with their own settings and AMS slots, top surfaces ironed), checked by slicing it with Bambu Studio, together with the STL files and a render, plus 3:4 and 4:3 MakerWorld covers with an English title, subtitle and tags if you agree when Claude asks. |
| [purchase-links](plugins/purchase-links) | **Work in progress.** On request (`/purchase` or "where can I buy this?"), asks for your region (continent / country) unless given, then gives verified links (5 by default) to trustworthy shops in that region (Amazon included) that deliver to you, with a comparison of price + shipping cost and a list of valid promo codes. Command: `/purchase`. |
| [dev-orchestration](plugins/dev-orchestration) | **Work in progress.** Manual commands `/full-team` and `/small-team`; Windows only for now. Organizes any software project as a team of specialized subagents (spec-critic, bdd, reviewer, frontend, backend) coordinated by the main session, with Clean Code limits, BDD, differential tests, performance budgets, a task registry, enforcement hooks and CI. |

## Installation (Claude Code)
```
/plugin marketplace add cowenberg/claude-skills
/plugin install make-3d@claude-skills
/plugin install purchase-links@claude-skills
/plugin install dev-orchestration@claude-skills
```

## Updating (Claude Code)
Refreshing the marketplace only fetches the latest plugin list and versions; installed plugins are updated separately.

**From a terminal**
```
claude plugin marketplace update claude-skills
claude plugin update make-3d@claude-skills
claude plugin update purchase-links@claude-skills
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
