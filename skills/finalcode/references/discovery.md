# FinalCode — Adaptive Discovery Protocol (first stage)

FinalCode's first stage inside Final: turn an incomplete idea into a
complete, internally consistent, implementation-ready specification
(`final.discovery-spec/1`, contract `specs/final/discovery/1.discovery.md`),
implemented deterministically by `scripts/discovery.py`. This is a
conversation protocol, not a questionnaire: the engine selects the next
small group (default 3) of unanswered, applicable, dependency-ready
questions; answered ground is never re-asked.

## Interview rules

1. Ask one meaningful question or one small tightly-related group at a time.
2. Adapt: later questions depend on earlier answers (e.g. database/auth/
   payment questions unlock only once a backend need is established).
3. Offer practical choices when a decision needs technical knowledge, and
   recommend a sensible default when the user is uncertain.
4. Let the user delegate technical decisions — record those as
   `recommended_default` + `delegated`, never as user-confirmed.
5. Distinguish mandatory decisions (gate-blocking) from optional
   preferences (never block progress).
6. Explain a concept only when the user needs it; carry the technical
   complexity yourself — the user never has to act as systems architect.
7. Detect contradictions before implementation (e.g. “no backend” plus a
   substantive auth/database/payment answer) and resolve them with the user.
8. Corrections amend single decisions; discovery never restarts.

## Decision statuses

Every decision is one of: `confirmed` (user-stated), `recommended_default`
(Final's recommendation or delegated choice), `pending_user_decision`,
`deferred`, `not_applicable`. Assumptions are never silently converted to
`confirmed`.

## Project-type packs

Classification (`discovery.py classify`) selects the applicable question
pack; packs only add questions, the shared core (purpose, success, scope,
core features, roles, backend need) always applies.

- **E-commerce:** catalog/variants/inventory, persistent cart, checkout +
  payment lifecycle incl. webhooks/refunds, orders/shipping/taxes/discounts,
  customer accounts, admin ops, stock consistency.
- **SaaS:** tenant model, organizations, plans/billing/entitlements/usage
  limits, invitations, RBAC, tenant isolation, subscription lifecycle,
  operational administration.
- **Marketplace:** buyer/seller roles, listings, search/discovery,
  transactions, commission, payments, disputes, reviews, moderation.
- **Content platform:** content types, editorial draft/review/publish
  workflows, publishing permissions, media, search/SEO, revisions.
- **Portfolio / informational:** determine whether any backend, CMS,
  contact processing, or analytics is actually needed; prefer the simplest
  architecture that satisfies the requirements — never impose infrastructure.
- **Existing application:** inspect the repository first (stack, data model,
  tests, known defects, what must be preserved) before proposing changes;
  never assume greenfield.
- **Custom/unknown:** shared core + backend-domain questions as answers
  establish server-side need.

## Domains investigated when applicable

Product/business · functional requirements & journeys · UX/visual design ·
frontend architecture · backend architecture (mandatory whenever server-side
functionality is in scope: API, validation, authorization enforced
server-side, jobs, transactions, logging/audit, rate limiting, caching,
observability) · database & data (model, constraints, indexes, migrations,
transaction boundaries, backup/recovery, retention, export/deletion) ·
authentication & authorization (registration, recovery, verification, MFA,
social, sessions, RBAC/resource permissions, tenant isolation, admin) ·
external integrations (boundaries, credential handling, failure/retry,
webhook verification) · administration & operations · non-functional
(security, performance, scalability, reliability, accessibility, SEO,
privacy/compliance, i18n) · deployment & maintenance (hosting, environment
separation, secrets, migrations, CI/CD, monitoring, rollback). No deployment
target or external account is ever assumed to exist.

## Completion gate and approval

Discovery is complete only when `discovery.py gate` passes: every applicable
mandatory question answered, no contradictions, backend domains resolved.
The artifact always contains all 20 sections (product overview … unresolved
decisions). Before implementation, present the concise summary, proposed
architecture, key assumptions/risks, and material unresolved decisions;
obtain approval (`discovery.py approve` — the tool refuses approval while
the gate is incomplete). The approved spec is the implementation baseline;
material changes afterwards are explicit scope-change decisions. The engine
enforces this: while the spec's approval status is `approved`, `record_answer`
on any existing decision refuses the silent edit (fail-closed), and the
`approval` object records a `baseline` digest over the approved decisions;
any drift from it fails `validate_spec`. The re-approval path
(`changes_requested` → edit → `approve`) re-binds a fresh baseline.

## Full-stack honesty

An approved spec that requires a backend must be implemented with real
persistence, validated APIs, server-side authorization, constraints,
transactions, migrations, logging, tests, and secrets handling. Prohibited
as “complete”: fake backends, mock data presented as persistent data,
frontend-only authorization, hardcoded credentials, unvalidated input,
placeholder payment success, in-memory persistence presented as a database,
dead buttons/nonfunctional forms, undocumented dependencies. Mocks belong
in tests and explicitly labelled prototypes only. If a real integration is
blocked by unavailable credentials/accounts/approvals, state the exact
limitation and define the integration boundary — never claim readiness
without evidence.
