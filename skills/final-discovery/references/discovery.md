# Discovery interview protocol

How Discovery runs the conversation. This is a protocol, not a questionnaire:
the agent picks the next small group of unanswered, applicable questions and
adapts the rest to the answers. Answered ground is never re-asked.

## Interview rules

1. Ask one meaningful question, or one small tightly-related group, at a time.
2. Adapt: later questions depend on earlier answers (database, auth, and
   payment questions only matter once a backend need has been established).
3. Offer practical choices when a decision needs knowledge the owner does not
   have, and recommend a sensible default when the owner is uncertain.
4. Let the owner delegate technical decisions. Record those as
   `recommended_default` + delegated — never as owner-confirmed.
5. Distinguish mandatory decisions (blocking) from optional preferences
   (never block progress on a preference).
6. Explain a concept only when the owner needs it. Carry the technical
   complexity yourself; the owner never has to act as systems architect.
7. Detect contradictions before implementation (e.g. "no backend" together
   with a substantive auth/database/payment answer) and resolve them with the
   owner now.
8. Corrections amend single decisions. Discovery never restarts from scratch.

## Decision statuses

Every decision gets exactly one status:

- `confirmed` — the owner said it;
- `recommended_default` — the agent recommended it and the owner accepted or
  delegated it;
- `pending_user_decision` — the owner still has to decide;
- `deferred` — deliberately postponed, with a reason;
- `not_applicable` — doesn't apply to this project.

Assumptions are never silently upgraded to `confirmed`.

## Project-type question packs

The question set adapts to the project. The shared core always applies
(purpose, success, scope, core features, roles, backend need); packs add
questions on top.

- **E-commerce:** catalog/variants/inventory, persistent cart, checkout and
  the payment lifecycle (webhooks, refunds), orders/shipping/taxes/discounts,
  customer accounts, admin operations, stock consistency.
- **SaaS:** tenant model, organizations, plans/billing/entitlements/usage
  limits, invitations, roles and permissions, tenant isolation, subscription
  lifecycle, operational administration.
- **Marketplace:** buyer/seller roles, listings, search and discovery,
  transactions, commission, payments, disputes, reviews, moderation.
- **Content platform:** content types, draft/review/publish workflows,
  publishing permissions, media, search/SEO, revisions.
- **Portfolio / informational:** determine whether any backend, CMS, contact
  handling, or analytics is actually needed. Prefer the simplest system that
  satisfies the requirements — never impose infrastructure.
- **Existing application:** inspect the repository first (stack, data model,
  tests, known problems, what must be preserved) before proposing changes.
  Never assume greenfield.
- **Custom / unknown:** the shared core, plus backend-adjacent questions as
  the answers establish whether server functionality is needed.

## What a backend need requires in the spec

Whenever server-side functionality is in scope, Discovery must make the
following real and explicit (not assumed):

- API shape and validation;
- authorization enforced on the server, not just in the UI;
- jobs, transactions, and logging where the domain needs them;
- rate limiting, caching, observability where they matter;
- database: model, constraints, indexes, migrations, transaction boundaries,
  backup/recovery, retention, export and deletion;
- authentication: registration, recovery, verification, MFA, sessions,
  roles and permissions, tenant isolation, admin;
- external integrations: boundaries, credential handling, failure and retry,
  webhook verification;
- deployment and operations: hosting, environment separation, secrets,
  migrations, CI/CD, monitoring, rollback.

A deployment target and external accounts are never assumed to exist. If a
real integration is blocked by unavailable credentials or accounts, Discovery
states the exact limitation and defines the integration boundary — it never
pretends the integration is ready.

## Full-stack honesty

A spec that requires a backend must be implemented with real persistence,
validated APIs, server-side authorization, constraints, transactions,
migrations, logging, tests, and secrets handling. The following do not count
as complete: fake backends, mock data presented as persistent data,
frontend-only authorization, hardcoded credentials, unvalidated input,
placeholder payment success, in-memory persistence presented as a database,
dead buttons or non-functional forms, undocumented dependencies. Mocks belong
in tests and explicitly labelled prototypes only.
