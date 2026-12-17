# FinalDeploy — Contract Design (PROPOSAL — FDEP reserved-inactive)

**Status: DESIGN PROPOSAL.** H resolved (D8.34): shared D-β namespace
`finalcode/finaldeploy`. FDEP tag remains `reserved-inactive` until its C-2/C-3
promotion gate is satisfied by explicit owner decision. No deployment execution is
authorized by this document.

Approved inputs: B-1 Assessing column (`finaldeploy` listed under Assessing)
[APPROVED]; D-β namespace scheme [APPROVED]; H resolution (D8.34) [DECIDED].

Proposed design (all [PROPOSAL]):
- Responsibility: deployment-readiness assessment + deployment authorization
  evidence. The capability *assesses and records*; actual deployment execution
  (external systems, credentials, irreversible actions) is owner-operated or
  separately authorized per operation — never inferred from assessment.
- Release artifact identity: B-6 references (hash-pinned) to release artifacts;
  environment boundary declared in envelope target/limitations.
- Approval & rollback: approval artifacts mirror harness approval semantics
  (evidence-bound, fail-closed); rollback is a new run referencing the prior
  release artifact, never mutation of history.
- Activation requirements: FDEP promotion decision, deployment-contract text
  approval, environment/permission model, failure-containment fixtures
  (missing evidence, stale artifact, unauthorized environment).
