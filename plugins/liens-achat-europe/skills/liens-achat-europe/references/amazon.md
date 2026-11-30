# Amazon in Europe

Amazon's European storefronts are trustworthy retailers when the offer is sold by Amazon itself, and they often ship across borders. Consider all of them, not only the one for the user's country.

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

## How to use them

1. **Access**: Amazon blocks automated page fetching (HTTP 503 in tests), and search snippets show stale prices (a snippet said €118 for an item really at €69.99). Verify Amazon offers in the browser (SKILL.md section 5), starting with the user's local storefront; check other storefronts only when the local one has no compliant offer or is notably expensive.
2. Start with the user's local storefront (or the nearest one if their country has none, e.g. Luxembourg, Austria, Portugal), then compare with amazon.de, amazon.fr and others that deliver there. Recommend the storefront with the best total price (item + shipping + any import fees), and mention a notably cheaper alternative storefront.
3. **Check delivery**: the product page must not say the item cannot be shipped to the selected location. Many items sold by Amazon ship within the EU, but third-party offers often do not.
4. **Check the seller**: "Ships from and sold by Amazon" (or the brand's official store) is preferred. For third-party sellers, give the seller's name and rating, or skip the offer.
5. **Check the variant**: Amazon product pages group variants (colour, edition, "used"); make sure the price read belongs to the new item in the recommended variant.
6. **Time-limited deals**: Amazon often shows "Ends in …" or "Deal of the day"; report the deadline (see SKILL.md section 7).
7. The same product usually has the same ASIN on every storefront. A link built as `https://www.amazon.<tld>/dp/<ASIN>` is allowed **only after opening it** and confirming it shows the right product; otherwise give only URLs found in search results. Strip tracking and affiliate parameters from Amazon URLs (keep `/dp/<ASIN>`).
8. **Diversity**: at most 2 of the links (1 when giving 3 links) may be Amazon storefronts, and only if their totals differ; the others must be non-Amazon shops, unless not enough compliant shops sell the product (say so).
