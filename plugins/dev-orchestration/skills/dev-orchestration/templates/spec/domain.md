# {{Domain name}}

Status: {{draft | stabilized on YYYY-MM-DD}} · Decisions: {{links to docs/decisions/}}

## Purpose

{{What this domain is for, in two or three sentences, in business language.}}

## Concepts

| Concept | Definition | Attributes that matter to the business |
|---|---|---|
| {{concept}} | | |

## Rules

Each rule is numbered, testable and tagged in scenarios as `@spec-{{domain}}-R<n>`.

- **R1** — {{rule}}.
  - Edge cases: {{empty, extreme values, later modification, deletion, concurrency, permissions, time}}.
- **R2** — {{rule}}.

## Acceptance criteria

- **AC1** (R1) — Given {{context}}, when {{action}}, then {{observable outcome}}.
- **AC2** (R2) — …

## Invariants involved

- INV-{{n}}: {{how this domain must respect it}}.

## Impact analysis (latest change)

| Area | Impact |
|---|---|
| Spec | {{other domains affected}} |
| Data | {{new or changed data, migration}} |
| Contract | {{routes / messages added or changed, or none}} |
| Screens | {{screens affected}} |
| Scenarios | {{feature files to add or update}} |

## Open questions

- {{question for the user, with options and a recommendation}} — none when stabilized.
