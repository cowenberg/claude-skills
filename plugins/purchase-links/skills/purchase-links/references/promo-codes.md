# Promo codes

Goal: lower the final bill with promo codes that are **valid and work** for the offers in the comparison table, and list them after the table.

## What Claude can and cannot check

Claude cannot try a code at checkout: the browser rule forbids adding to the basket or opening the checkout (SKILL.md section 5). A code is therefore listed only when its validity is **confirmed by a reliable source**, and the listing always says it was not tested at checkout. Never claim a code "works" without that source.

## Where to look

For each shop in the table (at most the 5 cheapest, to keep the search short), in this order:
1. **The shop itself**: banners or a "promo code" line on the product page, the shop's promotions / deals / coupons page, its newsletter or app offer ("10 % off your first order"). Amazon: "clip coupon" or "voucher" boxes on the product page, and promotions shown under the price.
2. **The brand**: the brand's own site or official social accounts announcing a code valid at that shop.
3. **Community deal sites with user confirmations**, only for recent posts: Dealabs (FR), Pepper / mydealz (DE), Pepper.com, Tweakers / Pepper.nl (NL), HotUKDeals (UK), Slickdeals (US), RedFlagDeals (CA), OzBargain (AU), or the region's equivalent.
   - **Access**: these sites often cannot be fetched (on 2026-12-14, nl.pepper.com returned HTTP 403 and Dealabs' search page returned an empty shell, its results needing JavaScript). Then read **one** of them, the main one for the delivery country, in the browser: its search page for the product, read only, never signing in, voting or commenting. Posts marked "expired" do not count.
   - A post for a shop that does not deliver to the user's country does not count either (e.g. a French shop's code for a Belgian user, unless that shop ships to Belgium with the code valid there).

**Never use** generic coupon aggregator sites that list dozens of unverified codes per shop (pages titled "Code promo X: -70 %", "100 % working codes"…), browser-extension coupon lists, referral or affiliate codes (they pay someone), or codes found only in a search snippet.

## When a code counts as valid

List a code only if **all** of these hold:
- **Source**: the shop or brand itself, or a community post from the last 14 days with at least one user confirming it worked and no recent reports that it expired.
- **Not expired**: the stated end date is in the future; without an end date, the source is from the last 14 days.
- **Applies to this offer**: the conditions shown (minimum basket, product category or brand exclusions, sold-by-the-shop only, delivery countries, new customers only, app only, payment method) are compatible with the item and the user's delivery country. When a condition cannot be checked, say so.
- **Not personal**: no single-use code issued to someone else, no employee or student code unless the user said it applies to them.

Codes that need a step from the user (newsletter sign-up, first order, app download, student account) may be listed, with that step written in the conditions.

## Offers without a code

Shops also lower the bill without a code: multi-buy offers ("€30 off 2 items"), quantity discounts, cashback or manufacturer rebates (ODR), bonuses for trading in an old device, price-match guarantees, newsletter sign-up offers whose amount is not stated. These are not promo codes:
- Do not put them in the code list.
- If one applies to this request (same shop, same item, the user's country), mention it in one line after the list, with its condition (e.g. "Logitech: €30 off when buying 2 items, no code needed").
- Count it in a total only when it applies automatically to this order (e.g. a quantity discount when the user buys that quantity); a rebate paid later is never counted in the total.

## Listing format

After the comparison table (and the refurbished table, if any), a **Promo codes** list, one line per code, best saving first:

- **Shop** — `CODE`: what it gives (e.g. "-10 %", "-€15 from €100", "free shipping"); conditions; valid until <date> (or "no end date, reported on <date>"); source ([shop's promo page](URL) / [Dealabs post, 2 confirmations](URL)); **total with code: €X** (vs €Y in the table).

Then:
- If a code changes which offer is cheapest, say so in one line ("With `CODE`, Shop B becomes the cheapest at €X").
- End with: "Codes checked against their source on <date>; not tested at checkout. Codes can stop working at any time."
- If no valid code was found, write one line: "No valid promo code found for these shops" (do not list doubtful ones).

Keep the comparison table itself on prices without codes, so the user can compare like with like.
