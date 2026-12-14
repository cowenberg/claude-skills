---
name: purchase-links
description: "Find where to buy a product: verified links (5 by default) to the product's own page, in stock, at trustworthy shops in the user's region (continent / country) that deliver to them, with a comparison table of price, shipping cost and total. Asks for the region first unless it is given. Use ONLY when the user runs /purchase or explicitly asks where to buy a product, for shop links, or for the best price to buy it, in any language (e.g. \"where can I buy this?\", \"où l'acheter ?\", \"find me shops for…\"). Do NOT use just because a product is recommended, compared or discussed."
---

# Shopping links

> Status: work in progress. When a rule does not fit the situation, follow its intent and tell the user.

Write your answer in the user's language.

**Apply this only on an explicit request**, in one of two ways:
- **`/purchase`**: a message that starts with `/purchase` (the plugin's command in Claude Code, or typed as plain text elsewhere, e.g. on claude.ai). Search for the product named after it, or the product(s) you last recommended if none is named (ask what to buy if there is none). Options written after it ("8 offers", "refurbished", "bundle", "deliver to France", "Europe", "no Amazon") apply to that request only.
- **An explicit question about where or how to buy a product**, in any language: "where can I buy this?", "où l'acheter ?", "find me shops / links / the best price for…", "waar kan ik dit kopen?". The product is the one named in the question, or the one being discussed.

**Do not apply it otherwise**: recommending, comparing or discussing a product (e.g. "which mouse should I buy?", "is model A better than model B?") does not trigger the shop search. Answer the question without shop links; you may end with one line such as "Want shop links? Use `/purchase` or ask where to buy it." If the user then asks, apply the skill.

Reference files, read when needed:
- `references/amazon.md`: Amazon's storefronts (Europe and other regions) and how to check them.
- `references/trust-check.md`: how to accept or reject a small or unknown shop.
- `references/promo-codes.md`: where to find promo codes, when a code counts as valid, and how to list them.
- `references/retailers.md`: shops per country and field (Europe only for now), which shops block automated reading, trust labels.

## 1. Options the user can set

The user can set these in the conversation or in their instructions (e.g. a CLAUDE.md line). Without a setting, use the default.

| Option | Default | Example of how the user sets it |
|---|---|---|
| Region (continent / delivery country) | **Asked before searching** (section 2) | "I live in Belgium", "deliver to France", "search in Europe" |
| Number of links | 5 (section 4) | "always give me 10 offers" |
| Bundle mode | **Off** | "bundle my order", "group the shipping", "purchase-links: bundle mode on" |
| Refurbished / used | **Off** | "include refurbished", "second-hand is fine", "purchase-links: refurbished on" |
| Promo codes | **On** (section 6, step 8) | "no promo codes", "purchase-links: promo codes off" |

**Refurbished / used** (only when turned on): after the new-item table, add a short second table, same columns plus **Condition** and **Warranty**, with up to 3 refurbished or used offers for the same reference from trustworthy sellers: the brand's official refurbished store, Amazon's own used/renewed offers sold by Amazon (e.g. "Amazon Resale", "Renewed"), retailer second-chance offers (e.g. Coolblue "Second Chance"), or refurbishment marketplaces with a seller warranty (e.g. Back Market, Refurbed). Give the condition grade and the warranty length as shown on the page (in the EU, refurbished items sold by a business usually carry at least a 1-year legal guarantee; say what the page states). The same rules apply: product page, in stock, delivers to the user, trust check for unknown sellers. Do not mix these offers into the new-item table. When the option is off, do not search for them; if you happen to see a refurbished offer much cheaper than the cheapest new one (about 25 % or more), mention it in one line under the table.

**Bundle mode** (only when turned on): when the request covers several products, after the tables, look for shops that sell several of them and compare the cheapest single order(s) against buying each item at its cheapest shop, counting one shipping cost per shop and free-shipping thresholds. Give the best combination as a short summary: "Shop A for items 1 and 2 (€84.50 incl. free shipping) + Shop B for item 3 (€19.90 + €4.95) = €109.35, vs €116.20 bought separately." With a single product, mention only a free-shipping threshold that is within about 20 % of the item price. When bundle mode is off, do not do this; at most mention once that it exists if shipping is a large part of the total.

## 2. Ask for the region first

**Before any search**, you need the region: the **continent** to search (Europe, North America…) and, when possible, the **delivery country**.

- **Already given?** Use it without asking when the region is stated in the request (`/purchase … deliver to France`, "where can I buy this in Canada?"), earlier in the conversation, or in the user's instructions or memory (e.g. "I live in Belgium").
- **Otherwise, ask** in one short question and **wait for the answer before searching**, e.g. "Which region should I search: which continent, and which country should it be delivered to?" Do not guess and do not start the search with an assumed region.
- **Continent only** (e.g. "Europe"): search shops on that continent that ship across it. If the user has not given a country, show the shipping column as each shop's standard rate within that continent, say so in the heading ("Shipping (standard, EU)"), and offer once to redo the shipping costs for a specific country.
- **Country only**: the continent is the one that country is on.

Then also determine:
- **Readable languages**: the user's language plus English, unless the user says otherwise.
- **Currency**: the delivery country's currency (EUR, CHF, GBP, USD, CAD…); with a continent only, the most common currency there (e.g. EUR for Europe).

## 3. Identify the exact product first

Before looking for shops, pin down what to buy:
- The **exact current reference**: brand, model, variant (colour, size, capacity, connection type, edition such as "Bluetooth Edition" vs "Bolt", "for Mac", "Business", regional versions such as plug type or keyboard layout) and, when available, the manufacturer part number or EAN/UPC. Search results often mix variants and older versions; use the reference to tell them apart.
- **Discontinued?** Check the brand's site or a large retailer. Signs: "discontinued", "see the new version", a large retailer marking it "no longer available" / "nooit meer leverbaar" / "plus commercialisé", a newer model of the same line on the brand's site, or clearance prices. If the product is discontinued, replaced or being phased out, say so in one line with the successor's name and search for the successor or an equivalent instead, unless the user wants that exact item (then look for remaining stock and say it is old stock).
- State the reference you searched for in the answer, so the user can check it is the one they want.

## 4. Rules for every link

**How many links**:
- **5 by default** (never fewer than 3, see section 6).
- **Up to 8** when it is worth it: many sellers, large price differences between them, or an expensive item where the extra offers can save real money. Stop adding rows once they are no cheaper or faster than the ones already listed.
- **3 per product** when the request covers more than 2 products, to keep it short.
- **The user's choice wins** (section 1).

Each link goes to a **different shop** and meets all of these:
1. **In the region**: shop based in the requested continent (or a shop elsewhere that runs a local store or warehouse there). When the shop and the delivery country are on opposite sides of a customs border (e.g. EU ↔ UK, EU ↔ Switzerland, US ↔ Canada), say so, and say whether the shop collects import taxes and duties at checkout or whether they are due on delivery.
2. **Trustworthy**: a large chain, the brand's official store or authorised distributor, a recognised professional supplier, or a small independent shop that passes `references/trust-check.md`. No Temu, AliExpress, Wish, Shein, or shops without a legal notice / company details. On a marketplace (Amazon, eBay, Bol, Cdiscount, Allegro, Walmart Marketplace…), prefer offers "sold and shipped by" the platform or the brand, and flag third-party sellers.
3. **Readable**: the site exists in one of the user's readable languages (or offers such a version).
4. **Delivers to the user**: to the delivery country, or within the continent when only a continent was given. Check the shop's shipping page or the product page; drop the shop if it does not.
5. **Points to the product itself**: the link opens the product page of the recommended item and variant, where it can be added to the basket. Never a home page, category or brand page, search results page, price comparison page, or similar product.
6. **In stock**: the product page shows the item in stock / available to order for delivery (e.g. "In stock", "Op voorraad", "Auf Lager", "En stock", "Delivered tomorrow", a stated delivery date). Out of stock, "currently unavailable", discontinued, pre-order only, "notify me when available" or store pick-up only offers do not count.

## 5. Where to look, and with which tools

**Order of preference**:
1. Shops in the delivery country, whatever their size: local independent shops and specialists as well as local versions of international chains.
2. Shops in neighbouring countries that ship there (same customs zone first).
3. Specialists for the field on the same continent, and the brand's official store for the region.

Always check Amazon's storefront(s) for the region too, when Amazon operates there (`references/amazon.md`). Include at least one independent or specialist shop when one meets all the rules; a small shop and a chain with the same total are equally good. `references/retailers.md` lists shops for Europe; for other regions, find the main retailers with a search.

**Tools**: use web search and page fetching first. Check `references/retailers.md` for shops known to block fetching, and do not waste attempts on them. Use a browser (browser extension, built-in browser pane, computer use) only:
- for a **major candidate** that blocks fetching: Amazon's local storefront, the delivery country's largest chain for the product type, or the brand's official store; or
- when, without it, fewer than 3 compliant links would remain; or
- to read the region's main community deal site for promo codes when it cannot be fetched (`references/promo-codes.md`).

In the browser:
- **Read only**. Never sign in, create an account, add to basket, open the basket or checkout, or accept anything beyond declining cookies. If a price, variant or stock is only visible after adding to the basket, mark it "not verified".
- **Privacy**: the browser may be signed in to the user's accounts and show their name, address or delivery location (e.g. Amazon's "Delivering to …"). Use this only to confirm delivery to their country; never repeat the address, name or account details in the answer, and do not treat it as the user's answer to the region question.
- Say in the answer which shops were checked with the browser.

## 6. Method

1. Search for the exact reference (section 3) with web search, querying several shops separately. Use a more thorough search mode when price and stock matter. To find small shops too: search in the delivery country's language with buying words ("buy", "kopen", "acheter", "kaufen", "comprar", "acquistare"…) plus the model; check price comparison sites and the brand's "where to buy" page; then link to the shop's own product page.
2. Only give URLs found in search results or opened pages: **never invent or reconstruct a link**. **Give clean links**: remove tracking and affiliate parameters from every URL (`utm_*`, `gclid`, `fbclid`, `ref`, `tag`, `aff`, `affiliate`, `partner`, `campaign`, `srsltid`, session IDs…), keeping only what is needed to open the right product and variant (e.g. `variant=`, `size=`, or a shop's variant code such as 3DJake's `sai=`). If unsure whether a parameter selects the variant, keep it. Never add an affiliate code.
3. **Never trust prices or stock from search snippets or comparison sites**: they are often stale or wrong. Read them on the product page.
4. **Check that each page is the right product**: the page title or heading names the recommended item and variant, not another model, a bundle or an accessory. A URL that redirects to a home page, category, search page or "product not found" is rejected. If a page is long and gets cut, check the price is plausible against the other shops.
5. **Find the shipping cost** to the delivery country (or the standard rate within the continent, section 2) from the product page or the shop's shipping page. Take the standard home delivery rate for one unit; note any free-shipping threshold. Many shops show shipping only at checkout: then write "not verified". Across a customs border, include import taxes/duties when the shop shows them, or flag them as not included.
6. If a page could not be read and the browser rule does not apply, the link does not count towards the minimum; give it only as an extra, marked "not verified".
7. Search more shops until you reach the target number of compliant links. If fewer are found, give the ones found and say why (few sellers, out of stock, discontinued…). If fewer than 3 are found, also suggest an equivalent product in stock at at least 3 compliant shops, or say what to search for and where.
8. **Promo codes**: for the shops in the table, look for promo codes that lower the final bill, following `references/promo-codes.md`. List only codes whose validity is confirmed by the shop, the brand, a recent community post with user confirmations, a partner media site, or a YouTube / Instagram creator's own page. Each code must be valid on the exact site of the offer, country version included (a code for a brand's French store may fail on its EU store). Partner-media and influencer codes pay their publisher: mark them "pays <name>". Never codes from generic coupon aggregators or personal referral codes. You cannot test a code at checkout (section 5), so say so.

## 7. Format

Start with the region and the exact reference searched (sections 2 and 3). Then, for each product, a **comparison table sorted by total (cheapest first)**, with the delivery country (or "standard, <continent>") in the shipping column heading:

| # | Shop (country) | Product | Price incl. tax | Shipping to <country> | Total | Stock / delivery |
|---|---|---|---|---|---|---|
| 1 | Shop A (BE) | [exact product name as shown on the page](product page URL) | €49.99 | €4.95 | **€54.94** | In stock, 1–2 days |
| 2 | Shop B (DE), independent shop | [exact product name](URL) | €47.90 | €7.90 | **€55.80** | In stock, 3–5 days |

- Prices in the delivery country's currency; convert and say so when a shop prices in another currency. Where prices are shown before sales tax (e.g. the US), say so and note that tax is added at checkout.
- When the shipping cost is not verified, write "not verified" and mark the total with "+ shipping"; sort such rows after the verified ones with the same price.
- **Time-limited deals**: when the page shows a deadline ("Ends in 11 h", "until 20/12", "Deal of the day"), add it to the row (e.g. "deal, ends today 23:59") and say the price may go back up; give the usual price when shown.
- Under the table, one line per notable point: cheapest total, fastest delivery, free-shipping thresholds, third-party sellers, customs, and for each independent shop the trust evidence found.
- With bundle mode on, add the bundle summary (section 1) after the tables.
- With refurbished / used on, add the second table (section 1) after the new-item table.
- Then the **Promo codes** list (`references/promo-codes.md`): one line per valid code with the shop, the code, the saving, its conditions, its end date, its source, "pays <name>" for partner-media and influencer codes, and the total with the code, best saving first; or one line saying none was found. The comparison table itself stays on prices without codes. Offers without a code (multi-buy, quantity discounts, cashback, price-match guarantees…) go in a separate short line, not in the code list.

End with one line on what was not verified, which shops were checked in the browser, and when prices and codes were checked (e.g. "Prices, shipping and stock checked on 2026-11-30; Amazon and Coolblue checked in the browser; shipping to Belgium not confirmed for LDLC.").
