---
name: liens-achat-europe
description: "Whenever Claude recommends a product to buy (hardware, part, accessory, gift, tool…), give verified links (5 by default) to the product's own page, in stock, at trustworthy European shops that deliver to the user's country, in a language the user reads, with a comparison table of price, shipping cost to that country and total. Use even when the user did not ask where to buy, whatever language the conversation is in."
---

# European shopping links

> Status: work in progress. When a rule does not fit the situation, follow its intent and tell the user.

Apply this every time you recommend a product to buy, even if the user did not explicitly ask where to buy it. Write your answer in the user's language.

## 1. Work out the delivery context

Before searching, determine:
- **Delivery country**: from the conversation, the user's stated location, memory or project instructions (e.g. a CLAUDE.md line such as "I live in Belgium"). If it is unknown, ask once in a short question, or, if you must answer straight away, state the assumption you made (e.g. "assuming delivery in France").
- **Readable languages**: the user's language plus English, unless the user says otherwise.
- **Currency**: the delivery country's currency (EUR, CHF, GBP, SEK, PLN…).

## 2. Rules for every link

For each recommended product, give links to **different shops**, as many as the target below, that meet all of the rules that follow.

**How many links**:
- **5 by default** (never fewer than 3, see section 5).
- **Up to 8** when it is worth it: many sellers, large price differences between them, or an expensive item where the extra offers can save real money. Stop adding rows once they are no cheaper or faster than the ones already listed.
- **3 per product** when you recommend more than 2 products in the same answer, to keep it short.
- **The user's choice wins**: if the user asks for a number of offers, in the conversation or in their instructions (e.g. "always give me 10 offers"), use it.

Rules for each link:
1. **In Europe**: shop based in the EU/EEA, Switzerland or the United Kingdom. When the shop and the delivery country are on opposite sides of a customs border (EU ↔ UK, EU ↔ Switzerland, EU ↔ Norway), say so: import VAT, duties and handling fees may apply.
2. **Trustworthy**: a large chain, the brand's official store or authorised distributor, a recognised professional supplier, **or a small independent shop that passes the trust check below**. Size is not a criterion: a small specialist with clear company details is as acceptable as a chain. No Temu, AliExpress, Wish, Shein, or shops without a legal notice / company details. On a marketplace (Amazon, Bol, Cdiscount, Allegro, eBay…), prefer offers "sold and shipped by" the platform or the brand, and flag third-party sellers.
3. **Readable**: the site exists in one of the user's readable languages (or offers such a version).
4. **Delivers to the user's country**: check the shop's shipping page or checkout info; drop the shop if it does not.
5. **Points to the product itself**: the link must open the product page of the recommended item (same brand, model, and variant such as size, colour, capacity or voltage), where it can be added to the basket. Never link to a home page, a category or brand page, a search results page, a price comparison page, or a similar product. If only such a page is found for a shop, do not count that shop; mention it as unverified at most.
6. **In stock**: the product page must show the item as in stock / available to order for delivery (e.g. "In stock", "Op voorraad", "Auf Lager", "En stock", or a stated delivery date). Out of stock, "currently unavailable", discontinued, pre-order only, "notify me when available" or store pick-up only offers do not count. On Amazon, the variant and seller you link must be the one that is in stock. Give the delivery time when shown (e.g. "ships in 5–7 days").

### Trust check for small and independent shops

A shop you do not know is acceptable when you can confirm, from its site or search results:
- **Company details**: legal notice / imprint / "about us" with company name, physical address in Europe, and a company or VAT number.
- **Clear terms**: shipping and returns pages, the EU 14-day right of withdrawal (for EU shops), usual payment methods (cards, PayPal, Bancontact, iDEAL, Klarna…), a contact email or phone.
- **Track record**, at least one of: reviews on an independent platform (Trustpilot, Trusted Shops, Google, Kiyoh, eKomi…) with a decent rating and volume; a national e-commerce trust label (see `references/retailers.md`); listed as an official dealer on the brand's site; recommended on established forums or comparison sites for the field.

Red flags, any one of which excludes the shop: no company details, payment only by bank transfer or crypto, prices far below every other shop, a very recent domain, many reviews about non-delivery, or copied product pages. Mark a small shop "independent shop" in the table so the user knows.

## 3. Order of preference

1. Shops in the delivery country, whatever their size: local independent shops and specialists as well as local versions of European chains.
2. Shops in neighbouring countries that ship there (same customs zone first).
3. European specialists for the field (electronics, fasteners, photo, 3D printing, bikes, music, model making, sewing…), often small businesses, and the brand's official EU/UK store.

**Include small shops**: do not stop at the big chains. Among the links, include at least one independent or specialist shop when one meets all the rules; it often has the best price, stock of niche items, or expert advice. A small shop and a chain with the same total are equally good; mention the small one's advantages (specialist, local, faster delivery) when relevant.

**Always check Amazon's European storefronts too** (see section 4), whatever the delivery country.

`references/retailers.md` lists well-known shops per country and per field as a starting point. It is not exhaustive and can be outdated: always confirm with a real search.

## 4. Amazon in Europe

Amazon's European storefronts are trustworthy retailers when the offer is sold by Amazon itself, and they often ship across borders. Consider all of them, not only the one for the user's country:

| Storefront | Country | Notes |
|---|---|---|
| amazon.de | Germany | Widest catalogue, often the lowest price; English interface available |
| amazon.fr | France | |
| amazon.it | Italy | |
| amazon.es | Spain | English interface available |
| amazon.nl | Netherlands | English interface available |
| amazon.com.be | Belgium | French, Dutch and English |
| amazon.pl | Poland | English interface available |
| amazon.se | Sweden | English interface available |
| amazon.ie | Ireland | |
| amazon.co.uk | United Kingdom | Outside the EU: customs for EU deliveries (Amazon often shows an "import fees deposit" at checkout) |

How to use them:
1. Start with the user's local storefront (or the nearest one if their country has none, e.g. Luxembourg, Austria, Portugal), then compare with amazon.de, amazon.fr and others that deliver there. Recommend the storefront with the best total price (item + shipping + any import fees), and mention a notably cheaper alternative storefront.
2. **Check delivery**: the product page must not say the item cannot be shipped to the selected location. Many items sold by Amazon ship within the EU, but third-party offers often do not.
3. **Check the seller**: "Ships from and sold by Amazon" (or the brand's official store) is preferred. For third-party sellers, give the seller's name and rating, or skip the offer.
4. The same product usually has the same ASIN on every storefront. A link built as `https://www.amazon.<tld>/dp/<ASIN>` is allowed **only after opening it** and confirming it shows the right product; otherwise give only URLs found in search results. Strip tracking and affiliate parameters from Amazon URLs (keep `/dp/<ASIN>`).
5. **Diversity**: at most 2 of the links (1 when giving 3 links) may be Amazon storefronts, and only if their totals differ; the others must be non-Amazon shops, unless not enough compliant shops sell the product (say so).

## 5. Method

**Tools: search and fetch first, browser only if indispensable.** Get the information with web search and by fetching pages (a web fetch / URL reading tool). Avoid browser tools (a browser extension, a built-in browser pane, computer use): they are slow and act in a real browser session. Use a browser only when **all** of these hold:
- the information is required by the rules above (product match, stock, delivery or shipping cost);
- search results and fetched pages do not give it (page needs JavaScript, blocks fetching, or shows the price only in the basket), and no other compliant shop gives it without a browser;
- without it, fewer than 3 compliant links would remain.

Otherwise mark the point "not verified" or move on to another shop. When you do use a browser: read only, never sign in, create an account, accept anything beyond declining cookies, or go past the basket; and say in the answer which shops were checked with the browser.

"Open the page" below means fetching it, not a browser, unless the conditions above are met.

1. Search for the exact product (model, reference, EAN) with web search, querying several shops separately, including at least two Amazon storefronts. Use a more thorough search mode when price and stock matter.
   To find small shops too: search in the delivery country's language with buying words ("kopen", "acheter", "kaufen", "comprar", "acquistare"…) plus the model; check price comparison sites that list independent shops (Idealo, Geizhals, Tweakers Pricewatch, Kieskeurig, LesNumériques, PriceRunner…) and the brand's "where to buy" or dealer locator page; for niche items, search specialist shops for the field. Then link to the shop's own product page, never to the comparison page.
2. Only give URLs actually found in search results or opened pages: **never invent or reconstruct a link**. When possible, open the page to confirm product, price, stock and delivery to the user's country.
3. **Check that each URL is the right product page**: the page title or heading must name the recommended item (brand + model + variant), not a different model, a bundle or an accessory for it. A URL that redirects to a home page, a category, a search page or a "product not found" page is rejected. When a page could not be opened, say that the product match was not confirmed.
4. **Check stock on the page itself**, not from a search snippet or a price comparison site, which are often out of date. If the stock status cannot be read (page not opened, stock shown only at checkout), the link does not count towards the minimum; give it only as an extra, marked "stock not verified".
5. **Find the shipping cost to the delivery country** for each offer: from the product page, the shop's shipping/delivery page for that country, or, only if indispensable (see Tools above), the basket when it shows it without an account. Take the standard home delivery rate for one unit; note any free-shipping threshold (e.g. "free from €50"). Across a customs border, add the import VAT/duties when the shop shows them (e.g. Amazon's import fees deposit), or flag them as not included. If the cost cannot be found, write "not verified" rather than guessing.
6. For each link, state: shop, country, price incl. VAT, shipping cost to the delivery country, total, stock status and delivery time, and anything that could not be verified.
7. Search more shops until you reach the target number of compliant links (see section 2). If fewer are found, give the ones found and say why (few sellers, out of stock elsewhere…). If fewer than 3 are found, also suggest an equivalent product in stock at at least 3 compliant shops, or say what to search for and where.

## 6. Format

For each product, a **comparison table sorted by total (cheapest first)**, with the delivery country in the shipping column heading:

| # | Shop (country) | Product | Price incl. VAT | Shipping to <country> | Total | Stock / delivery |
|---|---|---|---|---|---|---|
| 1 | Shop A (BE) | [exact product name as shown on the page](product page URL) | €49.99 | €4.95 | **€54.94** | In stock, 1–2 days |
| 2 | Shop B (DE), independent shop | [exact product name](URL) | €47.90 | €7.90 | **€55.80** | In stock, 3–5 days |

- Prices in the delivery country's currency; convert and say so when a shop prices in another currency.
- When the shipping cost is not verified, write "not verified" and mark the total with "+ shipping"; sort such rows after the verified ones with the same price.
- Under the table, one line per notable point: cheapest total, fastest delivery, free-shipping thresholds, third-party sellers, customs, and for each independent shop the trust evidence found (e.g. "Trustpilot 4.6/5, 2,000 reviews; BeCommerce label").

End with one line on what was not verified and when prices were checked (e.g. "Prices, shipping and stock checked on 2026-11-29; shipping to Belgium not confirmed for shop X.").
