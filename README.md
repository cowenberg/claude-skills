# claude-skills

My skills for Claude, published as a Claude Code plugin marketplace.

## Plugins
| Plugin | Description |
|---|---|
| [bambu-3mf-projet](plugins/bambu-3mf-projet) | Delivers a 3D-printable part as a ready-to-print Bambu Studio project (.3mf), already configured for a Bambu Lab A1, instead of a bare STL. |
| [liens-achat-europe](plugins/liens-achat-europe) | Whenever Claude recommends a product, gives verified links (5 by default) to trustworthy European shops (Amazon's European storefronts included) that deliver to your country, with a comparison of price + shipping cost. |

## Installation (Claude Code)
```
/plugin marketplace add cowenberg/claude-skills
/plugin install bambu-3mf-projet@claude-skills
/plugin install liens-achat-europe@claude-skills
```
Update: `/plugin marketplace update claude-skills`.

**claude.ai / Claude app**: zip the `plugins/<plugin>/skills/<skill>` folder and add it under Settings → Capabilities → Skills.

## License
MIT, see [LICENSE](LICENSE).
