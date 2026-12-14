---
description: Find where to buy a product - verified shop links in your region with a price + shipping comparison (purchase-links)
argument-hint: "[product] [options: 8 offers, refurbished, bundle, deliver to <country>, <continent>]"
---

The user ran `/purchase` to get shopping links. Apply the `purchase-links` skill now, as an explicit buying request: run the full shop search for this request.

Request: $ARGUMENTS

- **What to buy**: the product(s) named in the request. If the request names no product, use the product(s) you last recommended in this conversation. If there are none, ask in one short question what the user wants to buy, and stop there.
- **Options**: words in the request that match the skill's options apply to this request only, on top of the user's usual settings: a number of offers ("8 offers", "3 links"), "refurbished" / "used", "bundle", a region (a delivery country such as "deliver to France", or a continent such as "Europe"), "no Amazon", "no promo codes".
- **Region**: if neither the request, the conversation nor the user's instructions give the region, ask for it (continent / delivery country) in one short question and wait for the answer before searching.
- Then follow the skill's method and output format.
