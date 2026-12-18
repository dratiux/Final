# P20 — Security Threat Model (Workstream A)

Scope: the FinalCode verdict trust chain (router → FinalCode → FinalSecurity → envelope →
verdict → verify). Properties are kept distinct throughout: **Integrity** (bytes unmodified
since hashing) ≠ **Authenticity** (produced by the claimed code) ≠ **Execution provenance**
(a real scan ran) ≠ **Target binding** (scan covered *this* target state) ≠ **Freshness**
(scan is recent / same run) ≠ **Completeness** (scan covered the whole target).

Attacker model: a model or caller able to write files in the workspace and invoke bundled
scripts, but not assumed to control the host OS account of the victim user. A fully
compromised local account (attacker can run arbitrary code as the user) is out of scope —
no local-only mechanism survives it, and this design does not pretend otherwise.

## Scenario analysis (current state, evidenced)

| # | Scenario | Current status | Evidence |
|---|---|---|---|
| 1 | Hand-written attestation (`gates:[security/pass]`, no scan) | **Not mitigated** | Reproduced: READY exit 0 (D-A1) |
| 2 | Hand-written envelope, valid-looking SHA-256 | **Not mitigated** | Reproduced: Verify `verified` (D-A2) |
| 3 | Hand-written scan report, valid-looking SHA-256 | **Not mitigated** | Same reproduction; `check_reference` checks hash-of-present-bytes + `produced_by` key presence only |
| 4 | Replayed envelope from another execution (same target) | Partially mitigated | Hash binds report bytes; nothing binds run freshness except caller-supplied `ts` (unchecked) |
| 5 | Scan report for a different repository | **Not mitigated** | Verify never compares `report.target` to anything; forged bundle with foreign target verified |
| 6 | Scan of incomplete/empty target | **Not mitigated** | Empty dir → `completed`, 0 files (D-A3) |
| 7 | Modified report after scan | **Prevented/Detected** | Envelope `outcome_ref.sha256` mismatch → `stale-hash`, fail-closed when decision-bearing |
| 8 | Modified envelope after scan | Detected (partially) | Router B-6 consumption recomputes child hashes; Verify recomputes ref hashes — but a *replacement* envelope+report pair is scenario 2/3 |
| 9 | Path/symlink target confusion | Partially mitigated | Scanner `resolve()`s root and records resolved absolute target; symlinked *files inside* target are followed by `rglob` (content scanned is real bytes — acceptable); forged bundles bypass entirely (scenario 3) |
| 10 | Malicious host adapter bypassing Security | Partially mitigated | Router code derives completion from exit codes/hashes, not adapter text; but standalone `verdict.py` attestation path trusts any caller (scenario 1) |
| 11 | Forged `execution.status: completed` | **Not mitigated** | Status field is caller JSON; lifecycle check only requires valid `outcome_ref` hash (scenario 2) |
| 12 | Valid artifact copied from different target/commit | **Not mitigated** | No target/commit binding is checked anywhere in Verify (scenario 5) |

## What each candidate mechanism proves (honest evaluation)

- **Option A — hash-linked verification (status quo + stricter shape checks).** Proves:
  integrity and internal linkage. Does not prove execution, target, or freshness. Cheap,
  necessary, insufficient alone (D-A2 is the counterexample).
- **Option B — trusted execution receipt.** A proof object emitted *by the scan code path*
  binding capability, run_id, resolved target + git commit/dirty, report digest,
  files_scanned, observations/limitations counts, timestamps, scanner version, and a
  pattern-set digest. Verdict recomputes the report digest and cross-checks every binding.
  Proves: a correctly-shaped, internally consistent bundle tied to one target state.
  Does **not** by itself prove authenticity against a determined local forger who can
  recompute the same public digest — it raises the bar from “type JSON” to “reimplement the
  bundle format faithfully”, and (crucially, combined with router integration below)
  removes the *accidental/hallucinated* attestation class entirely.
- **Option C — trusted local execution registry.** Scanner appends each completed run to an
  append-only, hash-chained local log (outside the target tree); verdict requires a
  registry entry whose digest matches the presented proof. Adds replay/cross-run binding
  and an audit trail. Costs: persistence location/concurrency/cleanup/failure semantics;
  a local attacker with filesystem write access can still rewrite the chain — so it is
  tamper-evidence against casual forgery and useful forensics, not authenticity.
- **Option D — signed attestation.** Deterministic signatures (e.g. machine-local key in
  OS keyring / `ssh-keygen`-style signing) would provide authenticity. Costs: key
  generation/storage/rotation, distribution to every host, CI/non-interactive use,
  recovery — disproportionate for a local single-user tool whose attacker model already
  excludes account compromise. **Rejected for now**; revisit only if Final gains hosted/
  multi-user execution.

## Recommended design (ADR-001, summarised)

1. **Remove self-attestation as a READY path.** `verdict.py` must not accept caller-written
   `gates`/`gates_executed` shapes for READY. The router (and standalone CLI) obtain
   security evidence only from a **proof bundle** produced by the FinalSecurity code path.
2. **Proof bundle (Option B) + registry-lite (Option C-minimal):** `final_security.py`
   emits `final.security-proof/1` (as an envelope `outputs` entry) binding run_id, resolved
   target, git commit + dirty flag (reusing `_git_state` semantics), report SHA-256,
   files_scanned, observation/limitation counts, pattern-set digest, scanner version, and
   start/end timestamps; the scan also appends a hash-chained entry to a local registry
   file (default `~/.local/share/final/security-registry.jsonl`, overridable; failure to
   append degrades proof to “unregistered” → verdict treats as missing proof when the
   registry is required by policy — see ADR-001 for the exact rules).
3. **Verdict verification (in `verdict.py`, shared engine — not host/adapter code):**
   recompute report digest; require proof↔envelope↔report run_id/target/commit agreement;
   require `files_scanned > 0` and no unexplained `unavailable` limitations on in-scope
   extensions; require registry presence when a registry is configured; freshness = proof
   timestamp within the same routed run (router embeds proof run_id in the routing
   envelope) or, standalone, git-commit+clean-tree binding (replay of an identical-state
   proof is then semantically equivalent to a fresh scan).
4. **Legacy treatment:** pre-proof attestations → exit 3 with an explicit migration
   message; `security_exception` preserved only for the existing optional-security
   profiles, and recorded as a limitation (never silently READY).
5. **Exit semantics:** valid proof → existing verdict flow unchanged; missing proof →
   RESULT exit 3 (invalid input / integrity failure, never READY); forged/inconsistent
   bundle → exit 3 with `security proof` reason; wrong target/commit → exit 3;
   incomplete scan (0 files / undisclosed unavailable) → exit 3; legacy shape → exit 3
   (“unverified attestation format”). `NOT READY` (2) remains reserved for
   confirmed-critical-security findings, exactly as today.

Residual risk (accepted, documented): a local caller who can execute arbitrary code as the
user can fabricate a consistent bundle + registry chain; defeating that requires signatures
(Option D), rejected as disproportionate. The design eliminates accidental, lazy, and
model-hallucinated attestation and detects tampering/replay/wrong-target — the realistic
failure classes for this tool.

## P20.1 Resolution addendum (supersedes the registry-as-gate element above)

**Attacker levels.** A0 untrusted repo content · A1 untrusted AI agent (workspace
read/write, script invocation, JSON fabrication; **cannot** modify trusted verifier
implementation or protected state) · A2 same-uid process attacker (arbitrary local code
execution as the user) · A3 privileged local attacker (modifies runtime/OS boundaries).

**Property matrix for the resolved hybrid** (B = verdict-path independent invocation
[primary], A = hash-linked bundle [evidence], C-lite = optional audit registry):

| Property | A0 | A1 | A2 | A3 |
|---|---|---|---|---|
| Integrity | GUARANTEED | GUARANTEED | DETECTED (tamper vs recorded hashes) | OUT OF SCOPE |
| Authenticity / execution provenance | GUARANTEED (verdict scans itself; content is data) | GUARANTEED UNDER MODEL (verifier code unmodifiable by stipulation) | NOT MITIGATED if verifier files tampered; PARTIALLY MITIGATED for artifact-only forgery (ignored — rescan) | OUT OF SCOPE |
| Target binding | GUARANTEED (resolved root + git/tree tuple) | GUARANTEED | PARTIALLY (caller may choose a *different* target to audit — that is invocation choice, not forgery of this target) | OUT OF SCOPE |
| Freshness | GUARANTEED (rescan per run) | GUARANTEED | PARTIALLY (commit+dirty+digest binding standalone) | OUT OF SCOPE |
| Completeness | GUARANTEED (eligible ≥ 1, unavailable = 0, exclusions disclosed) | GUARANTEED | GUARANTEED for scan path | OUT OF SCOPE |
| Configuration binding | GUARANTEED (pattern-set digest) | GUARANTEED | DETECTED (digest mismatch) | OUT OF SCOPE |
| Implementation identity | GUARANTEED | GUARANTEED UNDER MODEL | NOT MITIGATED (code replacement is A2 tampering) | OUT OF SCOPE |

**Registry verdict (§8 evaluation):** writers = scanner code only *by convention*; under
A1-with-write-access, A2, and A3 every party who can run code as the user can also append,
rewrite, delete, or fully regenerate the hash chain (rollback undetectable without an
external anchor; 0600 permissions constrain other OS users only, never the same uid).
**Optional audit-only; never an authenticity or READY gate.** The system operates safely
without it under independent invocation.

**Target/completeness (§7 evaluation):** binding tuple = resolved canonical root + git
toplevel/commit/dirty (or tree digest when not a git repo or when dirty, where the digest
covers empty/symlink-escaping exclusions explicitly) + scope counts. Symlink root is
resolved; in-tree symlinks escaping the root are excluded + limitation; nested repos
excluded + reported; `.git` always excluded; unreadable in-scope files make proof
incomplete. Empty scan (`files_scanned = 0`, re-reproduced) is rejected: READY requires
≥1 eligible file, all eligible scanned, zero undisclosed unavailable — no
profile-dependent threshold (emptiness is profile-independent; the existing documented
security-exception profiles remain the only bypass).

**A2 feasibility addendum (owner-direction review).** Mechanisms that could in principle
separate trust from a same-uid attacker, assessed for the current deployment model
(copyable skill trees, five hosts, no daemon): dedicated service account + privileged
helper/daemon — *not feasible* without a privileged installer and ongoing service
lifecycle, and incompatible with skills-distribution; OS keychain signing keys —
interactive unlock breaks non-interactive/CI/host use, and same-uid processes can invoke
the oracle or extract exportable material; hardware tokens — cost/availability per user;
filesystem permissions / protected directories — bind other OS users only, never the
same uid. Conclusion recorded in ADR-001: **no A2 protection is claimed**; the hierarchy
of effort is A1-provable (independent invocation) → everything else explicitly residual.
The dedicated proof component (`security_proof.py`, ADR-001 follow-up) keeps invocation
and verification in trusted verifier code without embedding scanner orchestration in
`verdict.py`, and resolves the scanner only from the deterministic sibling path (no
env/PATH overrides), failing closed when it is absent.

## P20.2 addendum — scanner-replacement experiments & guarantee downgrade

Experiments (temporary copies only, `/tmp/opencode/p20.2/`, nothing in the repository
modified): **(i)** tampered scanner copy with emptied `PATTERNS` exits 0 with zero
observations over a secret-bearing target — in today's same-uid deployment the agent can
produce exactly this file in place; **(ii)** in-tree symlink to a file outside the target
is followed and its secret reported under the link name (scope expansion);
**(iii)** nested-repo files are scanned (only `.git/` skipped); **(iv)** `PYTHONPATH`
stdlib shadowing crashes the scanner (exit 1) while `-I` isolated invocation succeeds —
launcher must use `-I` + scrubbed environment + fixed argv + neutral cwd.

Consequence for the matrix above: the A1 "GUARANTEED UNDER MODEL" cells hold **only**
under the P20.2 `protected` trust class (scanner + proof component not writable by the
agent uid). In the current deployment (`same-uid-unprotected`: repo-local, global, and
clean-copy installs are all agent-writable — verified owner/uid/permissions on this host),
A1 scanner replacement is **NOT MITIGATED**, and Authenticity/Implementation identity
downgrade to PARTIALLY MITIGATED (accidental/lazy forgery prevented; deliberate scanner
replacement undetectable by that deployment). Snapshot binding (single-read hash-and-scan
+ post-scan reconciliation, ADR-001 P20.2) is unaffected by this downgrade and remains
the integrity core. No A2 protection is claimed in either class beyond what a
different-owner protected install gives against same-*user* (not same-owner) processes.

## P20.5 addendum — consolidated authorization

Row 6 is resolved by owner decision (**OWNER APPROVED — P20.4.2 ROW 6 — FAIL-CLOSED
INVALID PROOF**): invalid proof + approved bypass = `INVALID_EVIDENCE`, exit 3, READY
denied, never converted to BYPASSED or treated as missing proof. Threat-model consequence:
the "bypass laundering" path (present garbage proof, fall back to exception) is closed by
policy in the future implementation; Branch A/B separation and T4-bounded READY semantics
from P20.4/P20.4.1 stand unchanged. Consolidated register: [Decision Register](decision-register.md).

## P20.4.2 addendum — branch separation & revalidation

Authorization is now two disjoint branches (ADR-001 P20.4.2): **Branch A (PASS)** requires
eligible trust class + valid proof + T4-valid snapshot + completeness + no blocker;
**Branch B (BYPASSED)** requires an authorized profile + explicit exception + no blocker,
with **no proof/snapshot requirement** and no trusted-execution claim. No formula combines
them. Row 6 (invalid proof + bypass) is **OWNER DECISION REQUIRED**: existing evidence
shows malformed attestation *shape* blocks the exception path today (reproduced exit 3 with
exception present; valid bypass control READY with `attested: false`), so fail-closed
blocking is the recommended PROPOSAL — but no contract text governs invalid *proofs*, and
the alternative (bypass ignores invalid proof, recorded as limitation) remains open.
Verification modes are separated: historical bundle verification = integrity of stored
evidence only; current-state claims require fresh re-enumeration + manifest recompute +
digest comparison as a new event, never retroactive to the historical T4 attestation.

## P20.4.1 addendum — exception & temporal semantics

**Exception authority (FACT):** `core/certification-profiles.md` Optional-Gates listings
(Library/CLI/Open Source/Internal Tool/Experimental, lines 128–172) mirrored by
`verdict.py:80`; honored only there (`:284-287`, self-tested), blockers still win,
recorded as `security_gate_attested: false` + exception + limitation; absent from all
envelope/verify contracts. Semantics: **applicability bypass only** — it waives the
execution-evidence requirement for those profiles; it is not a trusted-execution bypass
and never yields PASS. Class 0 diagnostic + exception = `BYPASSED` (diagnostic recorded
separately). Presenting invalid proof + exception = `INVALID_EVIDENCE` exit 3 (PROPOSAL
rule: no fallback laundering). Full 8-row truth table in ADR-001 P20.4.1.

**Temporal model (FACT/PROPOSAL):** T0 enumerate → T1 single-read hash+scan → T2 post-scan
reconciliation → T3 proof verification → T4 final reconciliation → T5 verdict artifact →
T6 later consumption. READY = attestation about **T4**: manifest bytes were scanned and
the target still matched at T4. The T4→T5 micro-window and all post-T5 changes are
residual/documented, never claimed away. Historical verdicts are evidence of their T4
state only; current-state use requires revalidation (digest recompute) at consumption.

## P20.4 addendum — corrected A2 & complete TCB

**A2, precisely:** arbitrary code execution as the *ordinary user uid* (same uid as the
agent), no admin rights. It can write everything that uid owns and execute anything that
uid can execute; it **cannot** write different-owner protected files, impersonate the
owner uid, or replace the system interpreter. Against a Class 1 (different-owner)
installation A2 therefore cannot modify scanner/proof/verdict components, but **can**:
invoke the protected launcher on a chosen target (invocation choice, honestly bound),
tamper with the *target* during/after scanning (detected by snapshot reconciliation),
read protected files (read+execute by design), and fabricate *offline* bundles
(integrity-only mode — never READY-authorizing). An A2 who obtains owner/root privileges
is A3 by definition. Every GUARANTEED claim in ADR-001 now names attacker level, component,
assumption, mechanism, and residual per this model.

**Complete TCB (Class 1):** `verdict.py`, `security_proof.py` (new), `final_security.py`
(+pattern set), `validate_findings.py`, `profile_resolution.py`, gate-criteria file once
consumed, launcher entry, recorded interpreter + loaded stdlib surface, protected install
metadata. Non-TCB: router (caller), `envelope_writer.py`, `health_score.py`,
`artifact_policy.py`. Any TCB member left same-uid-writable demotes the installation to
Class 0 — the boundary is only as strong as its weakest READY-influencing component.

## P20.3 addendum — trust classes & protected-install feasibility

Trust classes (enforced at verdict time, ADR-001 P20.3): **Class 0 Unprotected** —
diagnostic only, READY always denied; **Class 1 Protected Local** — eligible after full
verification; **Class 2 External Trusted** — future, same eligibility. Unknown class
behaves as Class 0 for READY. A2 feasibility by mechanism: different-owner install
resists A1 and same-*user* A2 processes (they cannot write what they do not own) but not
an attacker with the owner's privileges or root (A3-adjacent — stated, not claimed);
service-account daemon and immutable-package variants add lifecycle burden disproportionate
to a class-1-local need; external service is the only option that also survives local
admin compromise, deferred with signing. macOS/Windows protected-install designs are
specified in ADR-001 but were **not experimentally verified** in this phase (no such hosts
available here) — feasibility beyond Linux is design-level only, hence PARTIALLY RESOLVED.
