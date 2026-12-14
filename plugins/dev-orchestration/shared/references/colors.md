# Colors — color-wheel harmony

Every interface follows Steve Krug's *Don't Make Me Think* **and** color-wheel theory: colors are chosen as one harmonious palette, derived from the color wheel, decided once for the product — never picked screen by screen. Color serves Krug's goals (visual hierarchy, obvious clickables, errors noticed at once); it is never decoration alone.

## Contents
- [The palette is the user's decision](#the-palette-is-the-users-decision)
- [Harmony schemes](#harmony-schemes)
- [Roles and proportions](#roles-and-proportions)
- [Readability and accessibility](#readability-and-accessibility)
- [Implementation: tokens only](#implementation-tokens-only)
- [Checks](#checks)

## The palette is the user's decision

- The palette is part of the design plan prepared with the frontend-design skill ([design.md](design.md)). Before the first screen, the orchestrator proposes it to the user: the base color (an existing brand color, or one chosen for the product's tone), the harmony scheme and why, the resulting colors with their roles, light and dark variants, and the contrast ratios of the main text/background pairs. Show the colors (hex values, and swatches when possible), with a recommendation.
- The user decides. The palette is recorded as a decision (`docs/decisions/YYYY-MM-DD-palette.md`) and summarized in `docs/spec/README.md`. Changing it later is again the user's decision.
- An agent that needs a color the palette does not provide does not invent one: it asks (see [roles.md](roles.md#unclear-points-go-to-the-user)).

## Harmony schemes

Positions are hue angles on the color wheel (12 steps of 30°). Pick one scheme for the whole product.

| Scheme | Hues | Effect | Use |
|---|---|---|---|
| Monochromatic | one hue, its tints and shades | calm, coherent, low risk | tools, content-first products; add one accent for actions if contrast is short |
| Analogous | 2–3 neighbors within about 60° | harmonious, soft | friendly or natural tone; take the accent from outside the range (often the complement) |
| Complementary | two opposite hues (180°) | strong contrast | one hue dominant, the other only as accent; never the two saturated side by side |
| Split-complementary | base + the two neighbors of its complement (150° and 210°) | contrast with less tension | **good default for most apps** |
| Triadic | three hues 120° apart | lively, playful | one dominant, the two others muted or for accents |
| Tetradic (square / rectangle) | four hues 90° apart, or two complementary pairs | rich, hard to balance | only with one clearly dominant hue and muted others |

## Roles and proportions

- **60-30-10:** about 60 % dominant (backgrounds, surfaces — usually neutrals tinted with the base hue), 30 % secondary (structure: headers, panels, secondary controls), 10 % accent.
- **Accent = action:** the accent is reserved for what users must notice or click (primary buttons, links, current state). Used elsewhere, it stops signaling "click here" (Krug: obvious clickables).
- **Neutrals** (text, borders, surfaces) are derived from the base hue, strongly desaturated, rather than pure grays: they keep the palette coherent.
- **Semantic colors** (success, warning, error, info) keep their conventional meaning — conventions win (Krug) — and are tuned to sit in the palette (lightness and saturation matched to it).
- **Tints and shades** inside a role vary lightness and saturation, not hue. Build the scales in a perceptual color space (OKLCH) so that steps look even.
- **Restraint:** a handful of hues in all; every extra hue must have a role.

## Readability and accessibility

Non-negotiable, whatever the scheme:

- Contrast (WCAG 2.2 AA): at least **4.5:1** for normal text, **3:1** for large text (24 px, or 18.7 px bold) and for UI components and focus indicators.
- Never color alone to carry meaning: an icon, a label or a pattern goes with it (color blindness). Check the palette with a color-blindness simulation (deuteranopia, protanopia, tritanopia).
- No saturated complementary colors as text on background (they vibrate).
- Dark mode, if any: the same harmony with its own tokens; lightness adjusted, saturation reduced, contrast checked again.

## Implementation: tokens only

- The palette is implemented once as design tokens in the frontend's folder (CSS custom properties, a theme file, Flutter `ThemeData`/`ColorScheme`…), named by role (`color-primary`, `color-accent`, `color-surface`, `color-text-muted`, `color-error`…), not by hue.
- Screens and components use tokens only: no raw color value (hex, rgb, hsl, named colors) outside the tokens file. Where the stack allows, enforce it with lint (for stylesheets, stylelint `color-no-hex` and `color-named: never` outside the tokens file).

## Checks

- **Frontend agent / developer:** each usability review (`docs/ux/<screen>.md`) has a *Colors* section: the scheme and tokens used, the accent's uses, the contrast ratios of the screen's text/background pairs, the color-blindness check.
- **Reviewer:** a contrast below the thresholds, or meaning carried by color alone → **blocking**; a raw color value or an off-palette color, an accent used for non-actions, a semantic color used against its convention → **to fix**; a palette question nobody decided → question for the user.
