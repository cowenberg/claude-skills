# liens-achat-europe

> **Work in progress.** The rules and the output format may still change. Links, prices, stock and shipping costs are checked when the answer is written; always confirm them on the shop's site before buying.

Claude skill / Claude Code plugin: whenever Claude recommends a product to buy, it gives **5 verified links** by default (up to 8 when many shops sell it at different prices, 3 per product when it recommends several, or the number you ask for) to different shops that are:

- based in Europe (EU/EEA, Switzerland, United Kingdom, with a customs warning across borders);
- trustworthy, whatever their size: large chains, official brand stores and authorised distributors, but also small independent shops and specialists that pass a trust check (company details, clear terms, independent reviews or a national trust label); no Temu/AliExpress/Wish/Shein;
- readable in your language or in English;
- delivering to **your** country (detected from the conversation or your instructions, asked once otherwise).

Amazon's European storefronts (.de, .fr, .it, .es, .nl, .com.be, .pl, .se, .ie, .co.uk) are always checked too: Claude compares them, keeps offers sold by Amazon that ship to your country, and uses at most 2 Amazon storefronts among the links.

Links always point to the product page of the recommended item (never a home, category or search page), only for items shown in stock on that page, always come from a real search, never invented, with price, stock and what could not be verified. Results come as a **comparison table** sorted by total: price, shipping cost to your country, total, stock and delivery time. Claude gathers the information with web search and page fetching, and uses a browser only when it is indispensable. A list of well-known shops per country is included as a starting point ([`references/retailers.md`](skills/liens-achat-europe/references/retailers.md)).

## Install

**Claude Code**

```
/plugin marketplace add cowenberg/claude-skills
/plugin install liens-achat-europe@claude-skills
```

**claude.ai / Claude desktop**: zip the [`skills/liens-achat-europe`](skills/liens-achat-europe) folder and upload it under *Settings → Capabilities → Skills*.

## Tell Claude where you live (optional)

Add a line to your instructions (claude.ai profile preferences, or `~/.claude/CLAUDE.md`), for example:

```
I live in Belgium; deliveries go there. I read French and English.
```

Without it, Claude asks once or states the country it assumed. The instruction can be written in any language, and Claude answers in yours.

## License

MIT, see [LICENSE](../../LICENSE).
