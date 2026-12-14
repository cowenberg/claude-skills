# purchase-links

> **Work in progress.** The rules and the output format may still change. Links, prices, stock and shipping costs are checked when the answer is written; always confirm them on the shop's site before buying.

Claude skill / Claude Code plugin: when you ask where to buy a product (or run `/purchase`), Claude first asks for your **region** (continent / delivery country) unless you already gave it, then gives **5 verified links** by default (up to 8 when many shops sell it at different prices, 3 per product when you ask for several, or the number you ask for) to different shops that are:

- based in your region (e.g. Europe, North America), with a customs warning when an offer crosses a customs border;
- trustworthy, whatever their size: large chains, official brand stores and authorised distributors, but also small independent shops and specialists that pass a trust check (company details, clear terms, independent reviews or a national trust label); no Temu/AliExpress/Wish/Shein;
- readable in your language or in English;
- delivering to **your** country, or within your continent if you only gave a continent.

Amazon's storefronts for your region are always checked too (in Europe: .de, .fr, .it, .es, .nl, .com.be, .pl, .se, .ie, .co.uk): Claude compares them, keeps offers sold by Amazon that ship to you, and uses at most 2 Amazon storefronts among the links.

Links always point to the product page of the recommended item (never a home, category or search page), only for items shown in stock on that page, always come from a real search, never invented, with price, stock and what could not be verified. Links are clean: tracking and affiliate parameters are removed, and no affiliate code is ever added. Results come as a **comparison table** sorted by total: price, shipping cost to your country, total, stock and delivery time. Before searching, Claude pins down the exact current reference (variant, part number) and checks whether the product is discontinued, in which case it looks for the successor. Time-limited deals are flagged with their deadline.

Claude also looks for **promo codes** that lower the final bill, and lists them after the table: shop, code, saving, conditions, end date, source and total with the code. Each code must be valid on the exact site of the offer, country version included (a brand's French and EU stores do not share codes). Only codes confirmed by a reliable source are listed: the shop, the brand, a recent community deal post with user confirmations, a partner media site, or a YouTube / Instagram creator. Partner-media and influencer codes are affiliate codes: they are marked **"pays <name>"**, because the site or creator that publishes them earns money when you use them. Codes from generic coupon sites and personal referral codes are never used. Claude cannot try a code at checkout, so the list says so: check the code in your basket. Offers without a code (multi-buy, quantity discounts, cashback) are mentioned on a separate line.

Claude gathers the information with web search and page fetching. It uses a browser only for major shops that block automated reading (such as Amazon) or when fewer than 3 offers could otherwise be verified, read only: it never adds to the basket or signs in, and never repeats the address or account details a signed-in browser may show.

Reference files: [`amazon.md`](skills/purchase-links/references/amazon.md), [`trust-check.md`](skills/purchase-links/references/trust-check.md), [`promo-codes.md`](skills/purchase-links/references/promo-codes.md) and [`retailers.md`](skills/purchase-links/references/retailers.md) (Europe only for now: shops per country, shops that block automated reading, national trust labels). For other regions, Claude finds the shops with a search.

## Install

> **Renamed**: this plugin was called `liens-achat-europe` before version 5.0.0 and `purchase-links-eu` before version 7.0.0. If you installed it under an old name, uninstall it (e.g. `/plugin uninstall purchase-links@claude-skills`), refresh the marketplace, then install `purchase-links`. Instructions that used an old name (e.g. `purchase-links: bundle mode on`) must use the new one.

**Claude Code**

```
/plugin marketplace add cowenberg/claude-skills
/plugin install purchase-links@claude-skills
```

**claude.ai / Claude desktop**: add the `cowenberg/claude-skills` marketplace in claude.ai's plugin settings and install `purchase-links` from it; claude.ai then updates it from the marketplace (see the repository [README](../../README.md#installation-claudeai--claude-app)).

## Usage

### When the skill runs

The skill runs **only when you ask for it**. It never adds shop links on its own.

| Trigger | Example | Notes |
|---|---|---|
| **Asking where to buy** | "where can I buy this?", "où l'acheter ?", "find me shops / the best price for…" | An explicit question about where or how to buy a product, in any language. No exact keyword needed |
| **`/purchase` command** (Claude Code) | `/purchase Logitech MX Master 3S` | Always runs the search. Also available as `/purchase-links:purchase` if another plugin uses the name `purchase` |
| **`/purchase` typed as text** (claude.ai and other apps without plugin commands) | `/purchase Logitech MX Master 3S` at the start of a message | The skill recognises it, as long as the skill itself is loaded |
| **Calling the skill directly** (Claude Code) | `/purchase-links:purchase-links` | Works, but longer than `/purchase` |

A question in plain words is recognised from the skill's description, so it depends on Claude reading it as a buying request; `/purchase` always runs the search.

### The `/purchase` command

```
/purchase Logitech MX Master 3S
/purchase Bambu Lab A1 hotend 0.4 mm hardened steel 8 offers refurbished
/purchase
```

- With a product name, Claude searches for that product.
- Without one, it uses the product(s) it last recommended in the conversation, or asks what you want to buy.
- Options after the product apply to that request only: a number of offers (`8 offers`), `refurbished`, `bundle`, a region (`deliver to France`, `Europe`), `no Amazon`.

### When the skill does not run

- Claude recommends, compares or discusses a product ("which mouse should I buy?", "is A better than B?"): it answers without shop links, and may offer them in one line. Ask where to buy it, or use `/purchase`, to get them.

## Region

Before searching, Claude needs the region: the continent to search and, ideally, the delivery country. It uses the region when you give it:

- in the request: `/purchase Logitech MX Master 3S deliver to France`, "where can I buy this in Canada?", `/purchase … Europe`;
- earlier in the conversation;
- in your instructions (claude.ai profile preferences, or `~/.claude/CLAUDE.md`), for example:

  ```
  I live in Belgium; deliveries go there. I read French and English.
  ```

Otherwise it asks you in one short question and waits for your answer before searching. With a continent only, it searches shops across that continent and shows each shop's standard shipping rate within it. The instruction can be written in any language, and Claude answers in yours.

## Options

Set them in the conversation or in your instructions:

| Option | Default | Example |
|---|---|---|
| Region (continent / delivery country) | asked before searching, unless given | `I live in Belgium`, `deliver to France`, `Europe` |
| Number of links | 5 | `always give me 10 offers` |
| Bundle mode | off | `purchase-links: bundle mode on` |
| Refurbished / used | off | `purchase-links: refurbished on` |
| Promo codes | on | `purchase-links: promo codes off`, or `no promo codes` after `/purchase` |

**Bundle mode** groups several recommended products by shop to save shipping and reach free-shipping thresholds, and shows the cheapest combination.

**Refurbished / used** adds a second table with up to 3 refurbished or used offers (brand refurbished stores, Amazon's own used offers, retailer second-chance offers, Back Market, Refurbed…), with condition and warranty.

## License

MIT, see [LICENSE](../../LICENSE).
