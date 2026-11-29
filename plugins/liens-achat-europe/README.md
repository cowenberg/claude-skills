# liens-achat-europe

Claude skill / Claude Code plugin: whenever Claude recommends a product to buy, it gives **5 verified links** to different shops that are:

- based in Europe (EU/EEA, Switzerland, United Kingdom, with a customs warning across borders);
- trustworthy (well-known retailers, official brand stores, authorised distributors; no Temu/AliExpress/Wish/Shein);
- readable in your language or in English;
- delivering to **your** country (detected from the conversation or your instructions, asked once otherwise).

Amazon's European storefronts (.de, .fr, .it, .es, .nl, .com.be, .pl, .se, .ie, .co.uk) are always checked too: Claude compares them, keeps offers sold by Amazon that ship to your country, and uses at most 2 Amazon storefronts among the 5 links.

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

Without it, Claude asks once or states the country it assumed.

---

## Français

Compétence Claude : quand Claude conseille un article à acheter, il donne **5 liens vérifiés** vers la page de l'article, en stock, dans des boutiques européennes fiables (sites Amazon européens compris), lisibles dans ta langue ou en anglais, qui livrent dans **ton** pays (déduit de la conversation ou de tes instructions, sinon demandé une fois). Il présente un **comparatif** trié par total : prix, frais de port vers ton pays, total, stock et délai. Il s'appuie sur la recherche web et la lecture des pages, et n'utilise le navigateur que si c'est indispensable. Les liens viennent toujours d'une vraie recherche, jamais inventés, avec ce qui n'a pas pu être vérifié.

Installation : voir ci-dessus. Pour indiquer ton pays, ajoute par exemple à tes instructions : « J'habite en Belgique ; les livraisons se font là-bas. »

## License

MIT, see [LICENSE](../../LICENSE).
