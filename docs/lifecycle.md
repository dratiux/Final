# The eight-stage lifecycle

Final coordinates eight official stages. The names, IDs and commands are
canonical and stable.

| # | Stage | ID | Command |
|---|---|---|---|
| 1 | Discovery | `final.discovery` | `/final-discovery` |
| 2 | Requirements | `final.requirements` | `/final-requirements` |
| 3 | Architecture | `final.architecture` | `/final-architecture` |
| 4 | Design | `final.design` | `/final-design` |
| 5 | Planning | `final.planning` | `/final-planning` |
| 6 | Development | `final.development` | `/final-development` |
| 7 | Verification | `final.verification` | `/final-verification` |
| 8 | Delivery | `final.delivery` | `/final-delivery` |

There is no ninth stage. Maintenance and evolution are continuous activities
performed across the lifecycle.

## Ordering

Each stage declares its dependencies in the canonical registry. A stage may
begin only when its upstream stages are approved (or recorded as skipped).
`/final` resolves the starting stage automatically; `/final-<stage>` validates
the same prerequisites.

## One stage at a time

A stage run produces its artifacts and evidence, updates Project State, and
stops. It recommends the next stage but never starts it. The transition needs
an explicit approval.

## Skipping

A stage may be skipped only when:

- it is **satisfied** (a valid approved artifact already exists), or
- it is **not applicable** (justified explicitly).

A skip is recorded in Project State with its reason, justification and an
approval bound to that exact justification. Skipping is never silent and never
self-authorized.

## Reopening

An approved stage can be reopened with a recorded reason and an A2 approval.
Reopening invalidates downstream artifacts and approvals derived from the old
revision, and the impact analysis records what must be re-run.

## Partial and failed work

A stage can end `partial`, `failed`, `blocked` or `interrupted`. None of these
is treated as completion. Dependents stop until the stage is resolved.

## Independent use

Every stage can be invoked on its own. The shared Project State keeps the
stages coherent when they are run separately.
