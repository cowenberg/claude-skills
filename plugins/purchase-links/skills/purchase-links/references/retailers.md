# Well-known European retailers (starting point)

This file covers Europe only. For other regions, find the main retailers, marketplaces and trust labels with a search.

Not exhaustive and may be outdated. Always confirm with a real search that the shop still exists, sells the product and delivers to the user's country. Never build a URL from this list: find the actual product page.

Last reviewed: 2026-11-30 (trust labels checked online; shop names not individually re-checked).

## Page access for automated reading

Observed in real tests on 2026-11-30 and 2026-12-14. Sites change their protection often: treat this as a hint, not a rule.

| Access | Shops | What to do |
|---|---|---|
| Fetch blocked or unreliable | Amazon (all storefronts, HTTP 503), Coolblue (403), Bambu Lab EU store (402), Pimoroni (429), Galaxus (timeout) | Do not retry fetching. Use the browser directly if the shop is a major candidate (see SKILL.md section 5), otherwise move on. On 2026-12-14 the built-in browser refused amazon.com.be: if the browser refuses a site, do not retry, and mark it "not verified" |
| Readable by fetch | 3DJake, 123-3D, LDLC, Logitech store (product and promotions pages), MediaMarkt.be (long pages get cut: check the price is plausible), Vanden Borre (long pages get cut), Bechtle, The Pi Hut, BerryBase, Kiwi Electronics, Discountoffice.be, HSC (shop.hsc.be) | Fetch the product page and the shipping page |

Shops that show shipping costs only at checkout (no published rate per country): LDLC, The Pi Hut, Bambu Lab EU store (free above a threshold), HSC. Mark their shipping "not verified" unless a rate is published elsewhere on the site.

Shops with a published Belgium rate (example of what to look for): 3DJake (delivery page, rate per country), 123-3D (dedicated Belgium page), Discountoffice.be (shipping page, one rate per order).

Community deal sites for promo codes: see `promo-codes.md` (Pepper blocks fetching, Dealabs needs the browser).

## Pan-European (several country sites)

- **General**: Amazon (.de, .fr, .it, .es, .nl, .com.be, .pl, .se, .ie, .co.uk; see `amazon.md`), eBay (brand stores and professional sellers only).
- **Electronics / IT**: MediaMarkt, Saturn (DE), Fnac, Conrad, Reichelt, Alternate, Coolblue (NL/BE/DE), Elgiganten/Elkjøp/Gigantti (Nordics), Mouser and Digi-Key EU, RS Components, Farnell.
- **DIY / tools**: Leroy Merlin, Hornbach, OBI, Bauhaus, Würth, Fabory, ManoMano.
- **Photo / video**: Kamera Express (NL/BE/DE), Foto Koch, Calumet, Digit-Photo (FR).
- **Music**: Thomann, Music Store, Bax Music.
- **Sport / outdoor / bikes**: Decathlon, Bike-Discount (Bike24), Bergzeit, Alltricks.
- **3D printing**: the printer brand's EU store (Bambu Lab EU, Prusa, Creality EU), 3DJake, 123-3D, Filamentworld.
- **Electronics hobby / maker**: The Pi Hut (UK), Pimoroni (UK), BerryBase (DE), Kiwi Electronics (NL), Elektor.

## By delivery country

| Country | Local shops to try first |
|---|---|
| Belgium | Amazon.com.be, Bol.com, Coolblue.be, MediaMarkt.be, Vanden Borre, Krëfel, Fnac.be, Brico, Hubo, Gamma |
| France | Amazon.fr, Fnac, Darty, Boulanger, LDLC, Cdiscount (sold by Cdiscount), Leroy Merlin, Castorama |
| Germany | Amazon.de, MediaMarkt, Saturn, Otto, Cyberport, Alternate, Notebooksbilliger, Conrad, Reichelt, OBI, Hornbach |
| Netherlands | Bol.com, Coolblue, MediaMarkt.nl, Amazon.nl, Alternate.nl, Azerty, Gamma, Praxis |
| Luxembourg | Amazon (.fr/.de/.com.be), Cactus, Hifi International, Kamera Express |
| Austria | Amazon.de (main storefront for Austria), MediaMarkt.at, Cyberport.at, Geizhals (price comparison), Hornbach.at |
| Switzerland | Digitec Galaxus, Brack, Interdiscount, Fust, Microspot (customs if shipped from the EU) |
| Spain | Amazon.es, El Corte Inglés, MediaMarkt.es, PcComponentes, Leroy Merlin |
| Portugal | Worten, Fnac.pt, PCDiga, Amazon.es |
| Italy | Amazon.it, MediaWorld, Unieuro, ePRICE (now mostly a marketplace: check the seller), Leroy Merlin |
| Ireland | Amazon.ie, Harvey Norman, Currys.ie (Amazon.co.uk: check customs) |
| United Kingdom | Amazon.co.uk, Argos, Currys, John Lewis, Scan, Overclockers, Screwfix (customs if shipped from the EU) |
| Poland | Allegro (official stores), x-kom, Morele, RTV Euro AGD, Media Expert |
| Nordics | Amazon.se, Elgiganten / Elkjøp / Gigantti, Komplett, Proshop, Power, Clas Ohlson, Prisjakt / PriceRunner (price comparison) |

Price comparison sites (Idealo, Tweakers Pricewatch, Geizhals, Kieskeurig, LesNumériques, Prisjakt, PriceRunner) help find shops; link to the shop itself, not the comparison page.

## Small and independent shops

This list only names larger shops; small independent shops and specialists are just as valid when they pass the trust check (`trust-check.md`). Ways to find them: search in the local language with a buying word and the model, comparison sites (they list many small shops), the brand's dealer locator, and specialist forums for the field.

National e-commerce trust labels that help confirm a small shop. Check that the label on the shop links to the issuer's own register; a label is a yearly or two-yearly snapshot, not a guarantee.

| Country | Labels |
|---|---|
| Belgium | Becom Trustmark (formerly BeCommerce), Verified by Safeshops, WebwinkelKeur |
| Netherlands | Thuiswinkel Waarborg, WebwinkelKeur |
| Germany | Trusted Shops, EHI Geprüfter Online-Shop |
| Austria | Trusted Shops, Österreichisches E-Commerce-Gütezeichen (status not confirmed online) |
| France | Trusted Shops |
| Spain | Confianza Online |
| Italy | Netcomm trustmark |
| Sweden | Trygg e-handel |
| Pan-European | Trusted Shops, Ecommerce Europe Trustmark (always shown together with a national label) |

Independent review platforms: Trustpilot, Trusted Shops, Google reviews, Kiyoh, eKomi, Feefo. Look at volume and recent reviews, not just the score.
