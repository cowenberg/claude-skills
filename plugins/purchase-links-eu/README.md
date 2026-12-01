# purchase-links-eu

> **Work in progress.** The rules and the output format may still change. Links, prices, stock and shipping costs are checked when the answer is written; always confirm them on the shop's site before buying.

Claude skill / Claude Code plugin: whenever Claude recommends a product to buy, it gives **5 verified links** by default (up to 8 when many shops sell it at different prices, 3 per product when it recommends several, or the number you ask for) to different shops that are:

- based in Europe (EU/EEA, Switzerland, United Kingdom, with a customs warning across borders);
- trustworthy, whatever their size: large chains, official brand stores and authorised distributors, but also small independent shops and specialists that pass a trust check (company details, clear terms, independent reviews or a national trust label); no Temu/AliExpress/Wish/Shein;
- readable in your language or in English;
- delivering to **your** country (detected from the conversation or your instructions, asked once otherwise).

Amazon's European storefronts (.de, .fr, .it, .es, .nl, .com.be, .pl, .se, .ie, .co.uk) are always checked too: Claude compares them, keeps offers sold by Amazon that ship to your country, and uses at most 2 Amazon storefronts among the links.

Links always point to the product page of the recommended item (never a home, category or search page), only for items shown in stock on that page, always come from a real search, never invented, with price, stock and what could not be verified. Links are clean: tracking and affiliate parameters are removed, and no affiliate code is ever added. Results come as a **comparison table** sorted by total: price, shipping cost to your country, total, stock and delivery time. Before searching, Claude pins down the exact current reference (variant, part number) and checks whether the product is discontinued, in which case it looks for the successor. Time-limited deals are flagged with their deadline.

Claude gathers the information with web search and page fetching. It uses a browser only for major shops that block automated reading (such as Amazon) or when fewer than 3 offers could otherwise be verified, read only: it never adds to the basket or signs in, and never repeats the address or account details a signed-in browser may show.

Reference files: [`amazon.md`](skills/purchase-links-eu/references/amazon.md), [`trust-check.md`](skills/purchase-links-eu/references/trust-check.md) and [`retailers.md`](skills/purchase-links-eu/references/retailers.md) (shops per country, shops that block automated reading, national trust labels).

## Install

> **Renamed**: this plugin was called `liens-achat-europe` before version 5.0.0. If you installed it under that name, uninstall it (`/plugin uninstall liens-achat-europe@claude-skills`), refresh the marketplace, then install `purchase-links-eu`. Instructions that used the old name (e.g. `liens-achat-europe: bundle mode on`) must use the new one.

**Claude Code**

```
/plugin marketplace add cowenberg/claude-skills
/plugin install purchase-links-eu@claude-skills
```

**claude.ai / Claude desktop**: zip the [`skills/purchase-links-eu`](skills/purchase-links-eu) folder and upload it under *Settings → Capabilities → Skills*.

## Usage

The skill works on its own: whenever Claude recommends a product to buy, it adds the shop links. To ask for them explicitly, use the `/purchase` command:

```
/purchase Logitech MX Master 3S
/purchase Bambu Lab A1 hotend 0.4 mm hardened steel 8 offers refurbished
/purchase
```

- With a product name, Claude searches for that product.
- Without one, it uses the product(s) it last recommended in the conversation, or asks what you want to buy.
- Options after the product apply to that request only: a number of offers (`8 offers`), `refurbished`, `bundle`, a delivery country (`deliver to France`), `no Amazon`.
- `/purchase` also runs the search when the skill would otherwise skip it (no buying intent detected, or after "no links").

In Claude Code the command comes with the plugin (also available as `/purchase-links-eu:purchase` if another plugin uses the same name). On claude.ai, type `/purchase …` as plain text at the start of your message: the skill recognises it.

## Tell Claude where you live (optional)

Add a line to your instructions (claude.ai profile preferences, or `~/.claude/CLAUDE.md`), for example:

```
I live in Belgium; deliveries go there. I read French and English.
```

Without it, Claude asks once or states the country it assumed. The instruction can be written in any language, and Claude answers in yours.

## Options

Set them in the conversation or in your instructions:

| Option | Default | Example |
|---|---|---|
| Delivery country | from context, otherwise asked | `I live in Belgium` |
| Number of links | 5 | `always give me 10 offers` |
| Bundle mode | off | `purchase-links-eu: bundle mode on` |
| Refurbished / used | off | `purchase-links-eu: refurbished on` |
| Skill on/off | on | `no links` for one answer, or `purchase-links-eu: off` |

**Bundle mode** groups several recommended products by shop to save shipping and reach free-shipping thresholds, and shows the cheapest combination.

**Refurbished / used** adds a second table with up to 3 refurbished or used offers (brand refurbished stores, Amazon's own used offers, retailer second-chance offers, Back Market, Refurbed…), with condition and warranty.

**Turning it off**: say "no links" or "just your opinion" and Claude answers without searching shops. It also skips the search when a product is only mentioned without buying intent, and offers in one line to find shops instead.

## License

MIT, see [LICENSE](../../LICENSE).
