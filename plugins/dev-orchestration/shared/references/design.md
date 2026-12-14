# Visual design — the frontend-design skill, Krug and the color wheel

Interface work uses Anthropic's **frontend-design** skill (plugin `frontend-design@claude-plugins-official`, installed with this plugin as a dependency). It gives each product a distinctive, deliberate visual identity instead of a templated look. Inside this organization it works together with Steve Krug's *Don't Make Me Think* and color-wheel harmony ([colors.md](colors.md)), under the rules below.

## Contents
- [Who uses it](#who-uses-it)
- [Precedence](#precedence)
- [The design plan is the user's decision](#the-design-plan-is-the-users-decision)
- [While building screens](#while-building-screens)
- [Checks](#checks)
- [When the skill is not available](#when-the-skill-is-not-available)

## Who uses it

- **Orchestrator:** loads the skill (`/frontend-design:frontend-design`) to prepare the design plan before the first screen, and again when a request changes the visual identity. It plans; it does not code screens.
- **Frontend agents and the developer:** the skill is preloaded in their definition (`skills:` field) and guides every screen they build.
- **Reviewer:** judges screens against the approved design plan, Krug's principles and [colors.md](colors.md).

## Precedence

When rules pull in different directions, the higher one wins:

1. **The user's decisions** — the brief, the approved design plan, recorded decisions. The skill itself says the brief's own words always win.
2. **Usability and accessibility** — Krug's conventions (navigation, obviously clickable elements, forms, errors explained simply, platform conventions), WCAG contrast, keyboard focus, reduced motion. A distinctive look never makes the user think about how to use the interface.
3. **Color-wheel harmony** — the palette follows one harmony scheme ([colors.md](colors.md)).
4. **The frontend-design skill** — aesthetic direction, typography, layout character, motion and interface copy, within the three rules above.

Boldness goes into identity (type, color, layout character, one memorable element), never into interaction conventions.

## The design plan is the user's decision

The skill works in two passes: a compact design plan first, reviewed against the brief before any code. Here that plan is a proposal to the user, prepared by the orchestrator before the first screen:

- **Subject:** what the product is, for whom, and the main job of its interface — from the spec; anything missing is a question to the user, not a guess.
- **Color:** 4–6 named base colors with their roles, built on one color-wheel harmony scheme, with contrast ratios ([colors.md](colors.md)).
- **Type:** one or two typeface families with their roles and a type scale; line length under about 80 characters.
- **Layout:** the layout concept (short description and ASCII wireframes of the main screens), alignment rules.
- **Principles:** what makes this product's interface its own, and the one element that carries the boldness.
- **Review against generic defaults:** the plan says which parts were revised because they looked like defaults any similar product would get, and why.

The user decides. The plan is recorded as a decision (`docs/decisions/YYYY-MM-DD-design-plan.md`), summarized in `docs/spec/README.md` (*Visual identity*), and implemented once as design tokens (color, type, spacing, radius, motion) in the frontend's folder. Changing it later is again the user's decision.

## While building screens

- Use the approved plan and its tokens only; a need the plan does not cover (a new color, a new type role, a different layout pattern) is a question for the user, not a local choice.
- Avoid the generic tells the skill lists (default palettes, all-caps labels above every heading, identical cards with the same shadow, decorative numbering, motion on every element…) unless the plan chose them on purpose.
- Motion only to show what changed after a user action, or one deliberate moment; respect reduced-motion settings.
- Interface copy: plain words from the user's point of view, actions named by what they do and named the same way through the flow, errors that say what happened and how to fix it (this matches Krug: omit needless words). User-visible text stays in translation files.
- Quality floor on every screen: responsive down to mobile, visible keyboard focus, reduced motion respected, contrast met. Critique the screen against the plan before reporting, with screenshots when the environment allows it.

## Checks

- **Usability review** (`docs/ux/<screen>.md`): adherence to the design plan, generic defaults avoided, plus the Krug and Colors sections.
- **Reviewer:** a departure from the approved plan or a generic default that the plan did not choose → **to fix**; anything that breaks usability or accessibility for the sake of the look → **blocking**.

## When the skill is not available

If the frontend-design skill is not in an agent's context (dependency not installed, or disabled by policy), the agent follows this page and [colors.md](colors.md), and says so in its report. The orchestrator tells the user, who can install it with `claude plugin install frontend-design@claude-plugins-official`.
