---
description: Find where to buy a product in Europe - verified shop links with a price + shipping comparison (purchase-links-eu)
argument-hint: "[product] [options: 8 offers, refurbished, bundle, deliver to <country>]"
---

The user ran `/purchase` to get shopping links. Apply the `purchase-links-eu` skill now, as an explicit buying request: run the full shop search even if the conversation shows no buying intent, and ignore an earlier "no links" for this request.

Request: $ARGUMENTS

- **What to buy**: the product(s) named in the request. If the request names no product, use the product(s) you last recommended in this conversation. If there are none, ask in one short question what the user wants to buy, and stop there.
- **Options**: words in the request that match the skill's options apply to this request only, on top of the user's usual settings: a number of offers ("8 offers", "3 links"), "refurbished" / "used", "bundle", a delivery country ("deliver to France", "to Germany"), "no Amazon".
- Then follow the skill's method and output format.
