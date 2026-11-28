---
name: liens-achat-europe
description: "Whenever Claude recommends a product to buy (hardware, part, accessory, gift, tool…), give at least 2–3 verified links to the product's own page, in stock, at trustworthy European shops that deliver to the user's country, in a language the user reads. Use even when the user did not ask where to buy. / Quand Claude conseille un article à acheter : au moins 2 ou 3 liens vérifiés vers des boutiques européennes fiables qui livrent dans le pays de l'utilisateur."
---

# European shopping links

Apply this every time you recommend a product to buy, even if the user did not explicitly ask where to buy it. Write your answer in the user's language.

## 1. Work out the delivery context

Before searching, determine:
- **Delivery country**: from the conversation, the user's stated location, memory or project instructions (e.g. a CLAUDE.md line such as "I live in Belgium"). If it is unknown, ask once in a short question, or, if you must answer straight away, state the assumption you made (e.g. "assuming delivery in France").
- **Readable languages**: the user's language plus English, unless the user says otherwise.
- **Currency**: the delivery country's currency (EUR, CHF, GBP, SEK, PLN…).

## 2. Rules for every link

For each recommended product, give **at least 2, ideally 3 links** to shops that meet all of these:
1. **In Europe**: shop based in the EU/EEA, Switzerland or the United Kingdom. When the shop and the delivery country are on opposite sides of a customs border (EU ↔ UK, EU ↔ Switzerland, EU ↔ Norway), say so: import VAT, duties and handling fees may apply.
2. **Trustworthy**: well-known retailer, the brand's official store or authorised distributor, or a recognised professional supplier. No Temu, AliExpress, Wish, Shein, or unknown shops without a legal notice / company details. On a marketplace (Amazon, Bol, Cdiscount, Allegro, eBay…), prefer offers "sold and shipped by" the platform or the brand, and flag third-party sellers.
3. **Readable**: the site exists in one of the user's readable languages (or offers such a version).
4. **Delivers to the user's country**: check the shop's shipping page or checkout info; drop the shop if it does not.
5. **Points to the product itself**: the link must open the product page of the recommended item (same brand, model, and variant such as size, colour, capacity or voltage), where it can be added to the basket. Never link to a home page, a category or brand page, a search results page, a price comparison page, or a similar product. If only such a page is found for a shop, do not count that shop; mention it as unverified at most.
6. **In stock**: the product page must show the item as in stock / available to order for delivery (e.g. "In stock", "Op voorraad", "Auf Lager", "En stock", or a stated delivery date). Out of stock, "currently unavailable", discontinued, pre-order only, "notify me when available" or store pick-up only offers do not count. On Amazon, the variant and seller you link must be the one that is in stock. Give the delivery time when shown (e.g. "ships in 5–7 days").

## 3. Order of preference

1. Shops in the delivery country, or the local version of a European chain.
2. Shops in neighbouring countries that ship there (same customs zone first).
3. European specialists for the field (electronics, fasteners, photo, 3D printing, bikes, music…) and the brand's official EU/UK store.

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
5. **Diversity**: count all Amazon storefronts as one retailer for the "at least 2 links" rule. Give the best Amazon offer plus at least one non-Amazon shop, unless no other compliant shop sells the product (say so).

## 5. Method

1. Search for the exact product (model, reference, EAN) with web search, querying several shops separately, including at least two Amazon storefronts. Use a more thorough search mode when price and stock matter.
2. Only give URLs actually found in search results or opened pages: **never invent or reconstruct a link**. When possible, open the page to confirm product, price, stock and delivery to the user's country.
3. **Check that each URL is the right product page**: the page title or heading must name the recommended item (brand + model + variant), not a different model, a bundle or an accessory for it. A URL that redirects to a home page, a category, a search page or a "product not found" page is rejected. When a page could not be opened, say that the product match was not confirmed.
4. **Check stock on the page itself**, not from a search snippet or a price comparison site, which are often out of date. If the stock status cannot be read (page not opened, stock shown only at checkout), the link does not count towards the minimum; give it only as an extra, marked "stock not verified".
5. For each link, state: shop, country, price incl. VAT, stock status and delivery time, and anything that could not be verified.
6. If fewer than 2 compliant links are found (for example because the item is out of stock in most shops), say so clearly, give the ones found, and suggest an equivalent product in stock at at least 2 compliant shops, or say what to search for and where.

## 6. Format

One short list per product:
- **Shop (country)**: [exact product name as shown on the page](product page URL) — price, in stock (delivery time), note (third-party seller, shipping costs, customs…).

End with one line on what was not verified (e.g. "Prices and stock checked on 2026-11-29; delivery to Belgium not confirmed for shop X.").
