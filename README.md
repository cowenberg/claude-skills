# claude-skills

My skills for Claude, published as a Claude Code plugin marketplace.

## Plugins
| Plugin | Description |
|---|---|
| [bambu-3mf-projet](plugins/bambu-3mf-projet) | Delivers a 3D-printable part as a ready-to-print Bambu Studio project (.3mf), already configured for a Bambu Lab A1, instead of a bare STL. |
| [liens-achat-europe](plugins/liens-achat-europe) | Whenever Claude recommends a product, gives verified links (5 by default) to trustworthy European shops (Amazon's European storefronts included) that deliver to your country, with a comparison of price + shipping cost. |
| [dev-orchestration](plugins/dev-orchestration) | **Work in progress.** Manual commands `/dev-full` and `/dev-compact`. Organizes any software project as a team of specialized subagents (spec-critic, bdd, reviewer, frontend, backend) coordinated by the main session, with Clean Code limits, BDD, differential tests, performance budgets, a task registry, enforcement hooks and CI. |

## Installation (Claude Code)
```
/plugin marketplace add cowenberg/claude-skills
/plugin install bambu-3mf-projet@claude-skills
/plugin install liens-achat-europe@claude-skills
/plugin install dev-orchestration@claude-skills
```
Update: `/plugin marketplace update claude-skills`.

**claude.ai / Claude app**: zip the `plugins/<plugin>/skills/<skill>` folder and add it under Settings → Capabilities → Skills.

## License
MIT, see [LICENSE](LICENSE).
