# FinalReview — Contract Design (PROPOSAL — FREV reserved-inactive)

**Status: DESIGN PROPOSAL.** FREV remains `reserved-inactive`; nothing here is approved
normative text and no implementation is authorized by this document.

Approved inputs: B-1 Assessing column (envelope R, outputs R, outcome_ref R, inputs C,
policy_ref O) [APPROVED]; FC finding schema frozen in FinalCode code [FACT];
B-2/B-3 semantics [APPROVED].

Proposed design (all [PROPOSAL] until owner promotion + contract approval):
- Responsibility: change review — evaluates a diff/change set as evidence and emits
  review findings in the producer's own finding vocabulary (never FinalCode FC schema
  unless explicitly declared; no `final.findings` exists).
- Review lifecycle: envelope execution states per B-5 only; review dispositions
  (approve/comment/request-changes) are outcome-artifact content, not lifecycle states.
- Evidence: change artifacts referenced via B-6; inputs conditional per B-1.
- Activation requirements: FREV tag promotion (C-3 gate evidence + owner approval),
  findings-vocabulary decision (own schema vs future shared findings contract),
  conformance fixtures (clean change, findings-bearing change, missing evidence).
