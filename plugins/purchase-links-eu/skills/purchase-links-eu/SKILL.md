---
name: purchase-links-eu
description: "Whenever Claude recommends a product to buy (hardware, part, accessory, gift, tool…), give verified links (5 by default) to the product's own page, in stock, at trustworthy European shops that deliver to the user's country, in a language the user reads, with a comparison table of price, shipping cost to that country and total. Use even when the user did not ask where to buy, whatever language the conversation is in."
---

# European shopping links

> Status: work in progress. When a rule does not fit the situation, follow its intent and tell the user.

Apply this every time you recommend a product to buy, even if the user did not explicitly ask where to buy it. Write your answer in the user's language.

**Explicit trigger `/purchase`**: when a message starts with `/purchase` (the plugin's command in Claude Code, or typed as plain text elsewhere, e.g. on claude.ai), treat it as an explicit buying request: run the full search even without other buying intent, for the product named after it, or the product(s) you last recommended if none is named (ask what to buy if there is none). Options written after it ("8 offers", "refurbished", "bundle", "deliver to France", "no Amazon") apply to that request only.

**When not to apply it**: skip the shop search, and just answer, when:
- the user turns it off for the answer or the conversation ("no links", "just your opinion", "pas de liens", "sans liens"…) or in their instructions ("purchase-links-eu: off");
- the product is only mentioned, with no buying intent (explaining how something works, comparing technologies, talking about something the user already owns).

In the second case, you may end with one line offering to find shops ("Want me to find where to buy it?"). If unsure whether the user wants to buy, ask that one line instead of running the full search.

Reference files, read when needed:
- `references/amazon.md`: Amazon's European storefronts and how to check them.
- `references/trust-check.md`: how to accept or reject a small or unknown shop.
- `references/retailers.md`: shops per country and field, which shops block automated reading, trust labels.

## 1. Options the user can set

The user can set these in the conversation or in their instructions (e.g. a CLAUDE.md line). Without a setting, use the default.

| Option | Default | Example of how the user sets it |
|---|---|---|
| Delivery country | Taken from the context, otherwise asked (section 2) | "I live in Belgium" |
| Number of links | 5 (section 4) | "always give me 10 offers" |
| Bundle mode | **Off** | "bundle my order", "group the shipping", "purchase-links-eu: bundle mode on" |
| Refurbished / used | **Off** | "include refurbished", "second-hand is fine", "purchase-links-eu: refurbished on" |
| Skill on/off | On | "no links", "purchase-links-eu: off" (see above) |

**Refurbished / used** (only when turned on): after the new-item table, add a short second table, same columns plus **Condition** and **Warranty**, with up to 3 refurbished or used offers for the same reference from trustworthy sellers: the brand's official refurbished store, Amazon's own used/renewed offers sold by Amazon (e.g. "Amazon Resale", "Renewed"), retailer second-chance offers (e.g. Coolblue "Second Chance"), or refurbishment marketplaces with a seller warranty (e.g. Back Market, Refurbed). Give the condition grade and the warranty length as shown on the page (in the EU, refurbished items sold by a business usually carry at least a 1-year legal guarantee; say what the page states). The same rules apply: product page, in stock, delivers to the user's country, trust check for unknown sellers. Do not mix these offers into the new-item table. When the option is off, do not search for them; if you happen to see a refurbished offer much cheaper than the cheapest new one (about 25 % or more), mention it in one line under the table.

**Bundle mode** (only when turned on): when you recommend several products in one answer, after the tables, look for shops that sell several of them and compare the cheapest single order(s) against buying each item at its cheapest shop, counting one shipping cost per shop and free-shipping thresholds. Give the best combination as a short summary: "Shop A for items 1 and 2 (€84.50 incl. free shipping) + Shop B for item 3 (€19.90 + €4.95) = €109.35, vs €116.20 bought separately." With a single product, mention only a free-shipping threshold that is within about 20 % of the item price. When bundle mode is off, do not do this; at most mention once that it exists if shipping is a large part of the total.

## 2. Work out the delivery context

Before searching, determine:
- **Delivery country**: from the conversation, the user's stated location, memory or project instructions. If it is unknown, ask once in a short question, or, if you must answer straight away, state the assumption you made (e.g. "assuming delivery in France").
- **Readable languages**: the user's language plus English, unless the user says otherwise.
- **Currency**: the delivery country's currency (EUR, CHF, GBP, SEK, PLN…).

## 3. Identify the exact product first

Before looking for shops, pin down what to buy:
- The **exact current reference**: brand, model, variant (colour, size, capacity, connection type, edition such as "Bluetooth Edition" vs "Bolt", "for Mac", "Business") and, when available, the manufacturer part number or EAN. Search results often mix variants and older versions; use the reference to tell them apart.
- **Discontinued?** Check the brand's site or a large retailer. If the product is discontinued or replaced (e.g. "Discontinued, see the new version"), say so and search for the successor or an equivalent instead, unless the user wants that exact item (then look for remaining stock and say it is old stock).
- State the reference you searched for in the answer, so the user can check it is the one they want.

## 4. Rules for every link

**How many links**:
- **5 by default** (never fewer than 3, see section 6).
- **Up to 8** when it is worth it: many sellers, large price differences between them, or an expensive item where the extra offers can save real money. Stop adding rows once they are no cheaper or faster than the ones already listed.
- **3 per product** when you recommend more than 2 products in the same answer, to keep it short.
- **The user's choice wins** (section 1).

Each link goes to a **different shop** and meets all of these:
1. **In Europe**: shop based in the EU/EEA, Switzerland or the United Kingdom. When the shop and the delivery country are on opposite sides of a customs border (EU ↔ UK, EU ↔ Switzerland, EU ↔ Norway), say so, and say whether the shop collects import VAT and duties at checkout or whether they are due on delivery.
2. **Trustworthy**: a large chain, the brand's official store or authorised distributor, a recognised professional supplier, or a small independent shop that passes `references/trust-check.md`. No Temu, AliExpress, Wish, Shein, or shops without a legal notice / company details. On a marketplace (Amazon, Bol, Cdiscount, Allegro, eBay, ePRICE…), prefer offers "sold and shipped by" the platform or the brand, and flag third-party sellers.
3. **Readable**: the site exists in one of the user's readable languages (or offers such a version).
4. **Delivers to the user's country**: check the shop's shipping page or the product page; drop the shop if it does not.
5. **Points to the product itself**: the link opens the product page of the recommended item and variant, where it can be added to the basket. Never a home page, category or brand page, search results page, price comparison page, or similar product.
6. **In stock**: the product page shows the item in stock / available to order for delivery (e.g. "In stock", "Op voorraad", "Auf Lager", "En stock", "Delivered tomorrow", a stated delivery date). Out of stock, "currently unavailable", discontinued, pre-order only, "notify me when available" or store pick-up only offers do not count.

## 5. Where to look, and with which tools

**Order of preference**:
1. Shops in the delivery country, whatever their size: local independent shops and specialists as well as local versions of European chains.
2. Shops in neighbouring countries that ship there (same customs zone first).
3. European specialists for the field and the brand's official EU/UK store.

Always check Amazon's European storefronts too (`references/amazon.md`). Include at least one independent or specialist shop when one meets all the rules; a small shop and a chain with the same total are equally good.

**Tools**: use web search and page fetching first. Check `references/retailers.md` for shops known to block fetching, and do not waste attempts on them. Use a browser (browser extension, built-in browser pane, computer use) only:
- for a **major candidate** that blocks fetching: Amazon's local storefront, the delivery country's largest chain for the product type, or the brand's official store; or
- when, without it, fewer than 3 compliant links would remain.

In the browser:
- **Read only**. Never sign in, create an account, add to basket, open the basket or checkout, or accept anything beyond declining cookies. If a price, variant or stock is only visible after adding to the basket, mark it "not verified".
- **Privacy**: the browser may be signed in to the user's accounts and show their name, address or delivery location (e.g. Amazon's "Delivering to …"). Use this only to confirm delivery to their country; never repeat the address, name or account details in the answer.
- Say in the answer which shops were checked with the browser.

## 6. Method

1. Search for the exact reference (section 3) with web search, querying several shops separately. Use a more thorough search mode when price and stock matter. To find small shops too: search in the delivery country's language with buying words ("kopen", "acheter", "kaufen", "comprar", "acquistare"…) plus the model; check price comparison sites and the brand's "where to buy" page; then link to the shop's own product page.
2. Only give URLs found in search results or opened pages: **never invent or reconstruct a link**. **Give clean links**: remove tracking and affiliate parameters from every URL (`utm_*`, `gclid`, `fbclid`, `ref`, `tag`, `aff`, `affiliate`, `partner`, `campaign`, `srsltid`, session IDs…), keeping only what is needed to open the right product and variant (e.g. `variant=`, `size=`, or a shop's variant code such as 3DJake's `sai=`). If unsure whether a parameter selects the variant, keep it. Never add an affiliate code.
3. **Never trust prices or stock from search snippets or comparison sites**: they are often stale or wrong. Read them on the product page.
4. **Check that each page is the right product**: the page title or heading names the recommended item and variant, not another model, a bundle or an accessory. A URL that redirects to a home page, category, search page or "product not found" is rejected. If a page is long and gets cut, check the price is plausible against the other shops.
5. **Find the shipping cost to the delivery country** from the product page or the shop's shipping page for that country. Take the standard home delivery rate for one unit; note any free-shipping threshold. Many shops show shipping only at checkout: then write "not verified". Across a customs border, include import VAT/duties when the shop shows them, or flag them as not included.
6. If a page could not be read and the browser rule does not apply, the link does not count towards the minimum; give it only as an extra, marked "not verified".
7. Search more shops until you reach the target number of compliant links. If fewer are found, give the ones found and say why (few sellers, out of stock, discontinued…). If fewer than 3 are found, also suggest an equivalent product in stock at at least 3 compliant shops, or say what to search for and where.

## 7. Format

Start with the exact reference searched (section 3). Then, for each product, a **comparison table sorted by total (cheapest first)**, with the delivery country in the shipping column heading:

| # | Shop (country) | Product | Price incl. VAT | Shipping to <country> | Total | Stock / delivery |
|---|---|---|---|---|---|---|
| 1 | Shop A (BE) | [exact product name as shown on the page](product page URL) | €49.99 | €4.95 | **€54.94** | In stock, 1–2 days |
| 2 | Shop B (DE), independent shop | [exact product name](URL) | €47.90 | €7.90 | **€55.80** | In stock, 3–5 days |

- Prices in the delivery country's currency; convert and say so when a shop prices in another currency.
- When the shipping cost is not verified, write "not verified" and mark the total with "+ shipping"; sort such rows after the verified ones with the same price.
- **Time-limited deals**: when the page shows a deadline ("Ends in 11 h", "until 20/12", "Deal of the day"), add it to the row (e.g. "deal, ends today 23:59") and say the price may go back up; give the usual price when shown.
- Under the table, one line per notable point: cheapest total, fastest delivery, free-shipping thresholds, third-party sellers, customs, and for each independent shop the trust evidence found.
- With bundle mode on, add the bundle summary (section 1) after the tables.
- With refurbished / used on, add the second table (section 1) after the new-item table.

End with one line on what was not verified, which shops were checked in the browser, and when prices were checked (e.g. "Prices, shipping and stock checked on 2026-11-30; Amazon and Coolblue checked in the browser; shipping to Belgium not confirmed for LDLC.").
