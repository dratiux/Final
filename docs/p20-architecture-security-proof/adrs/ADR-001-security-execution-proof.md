# ADR-001 — Security Execution Proof

**Status: PROPOSED — READY FOR OWNER APPROVAL** (P20.5 consolidation below;
cross-platform protected-install validation remains outstanding, see P20.4 §cross-platform) ·
earlier P20/P20.1 text preserved for history) ·
Date: 2026-12-17 · Workstream A

## P20.1 Resolution (supersedes the Decision section below where they conflict)

**Problem with the P20 proposal:** a hash-linked bundle + local registry, both writable by
the same agent/process that presents them, prove integrity only — under attacker level A1
(untrusted AI agent: can read/write workspace files, run permitted scripts, fabricate JSON;
**cannot** modify the trusted verifier implementation or its protected state) a fabricated
bundle + registry entry passes every hash check (reproduced P20/P20.1: forged bundle →
FinalVerify `verified`). The registry therefore cannot be an authenticity gate.

**Resolved recommendation — hybrid (B-primary):**
1. **Independent invocation (primary mechanism).** The trusted verdict path (router, or
   standalone `verdict.py` via a shared proof module in FinalCode's verifier code)
   **invokes the FinalSecurity scan itself** over the target it derives from its own
   invocation arguments (router `--target`; CLI `--target`, newly required for READY),
   never from caller-supplied attestation JSON. Hand-written attestations are rejected
   (exit 3, migration message). Against A1 this is *guaranteed* execution provenance:
   READY implies the verifier's own code ran the scanner on the bound target this run.
   Against A2 (same-uid process attacker who may also tamper with verifier files) no
   local mechanism guarantees authenticity — out of scope by definition; against A3
   (privileged local attacker) out of scope entirely.
2. **Hash-linked bundle (evidence format, from Option A).** The scan emits report +
   envelope + proof (`final.security-proof/1`: run_id, resolved target root + git
   toplevel/commit/dirty *or* non-git tree digest, report digest, files_scanned/eligible
   counts, pattern-set digest, scanner version, timestamps). This gives integrity,
   target binding, completeness evidence, and auditability — explicitly **not**
   authenticity on its own (spec §6 guarantee boundary: hashes detect change relative to
   a trustworthy recorded hash; `produced_by` is self-declared; no signing in v1).
3. **Target binding tuple:** `{resolved_root, git_toplevel+commit+dirty | tree_digest,
   scope(exts, eligible, scanned, excluded_nested, unavailable)}` where `tree_digest`
   hashes sorted `(relpath, sha256(content))` over scanned files. Commit alone is
   insufficient when dirty; path alone is substitutable. Symlinked files resolving
   outside the root are excluded and reported as limitations; nested git repositories
   are excluded from scope and reported; `.git` internals always excluded.
4. **Completeness policy:** READY requires `eligible ≥ 1`, `scanned == eligible`, and
   zero undisclosed `unavailable` files (empty repo → incomplete → exit 3). No
   profile-dependent threshold: an empty/ineligible target has nothing to verify under
   any profile (the documented `security_exception` path remains the only bypass, for
   existing optional-security profiles only).
5. **Registry: OPTIONAL, audit-only.** A hash-chained append-only log is retained purely
   as forensic audit history. It is **not** required for READY and proves nothing about
   authenticity under A2 (same-uid forge/rewrite/rollback undetectable without an
   external anchor; file permissions bind other users, not the same uid). Systems operate
   safely without it under mechanism (1). Deployments may enable it for audit.
6. **Signing (Option D): rejected for now.** Same-uid key storage is readable by A2/A1
   code execution; interactive keyring unlock breaks non-interactive hosts; rotation/revocation/backup
   burden buys cross-machine verification this local deployment does not need. Revisit
   only if hosted/multi-machine verification becomes a requirement.
7. **Freshness/replay:** trusted-invocation mode rescans every run (replay moot).
   Bundle-verification mode (FinalVerify-style) proves integrity/binding only and must
   never by itself authorize READY.

**Property summary (hybrid):** Integrity GUARANTEED (A1/A2 artifact tamper detected);
Authenticity GUARANTEED UNDER A1 (verifier-invoked execution) / NOT MITIGATED under
A2-code-tampering (out of scope) / OUT OF SCOPE A3; Execution provenance as Authenticity;
Target binding GUARANTEED (tuple + rescan); Completeness GUARANTEED (floor + disclosure);
Freshness GUARANTEED in trusted-invocation mode, PARTIALLY MITIGATED (commit/dirty/digest
binding) standalone; Configuration binding GUARANTEED (pattern-set digest in proof);
Implementation identity GUARANTEED UNDER A1 (verifier runs installed scanner code);
Failure handling fail-closed throughout.

**Contract compatibility:** envelope remains `final.envelope/1.0` (proof is an additive
`outputs` reference; `produced_by.version` = proof contract's implemented `1` per spec
§9.9, not the product version); new registry entry `final.security-proof` v1 justified
(distinct artifact semantics consumers must validate); `run_id` (UUID4, spec §9.1) binds
report+envelope+proof of one execution; legacy envelopes remain FinalVerify-verifiable
for integrity but cannot authorize READY (explicit migration policy, exit 3 message).

**P21 acceptance criteria (from P20.1 §13):** hand-written attestation cannot produce
READY; forged envelope cannot; forged report cannot; wrong-target proof cannot; empty/
incomplete scan cannot; stale proof (different commit/dirty/digest) cannot; valid trusted
execution produces READY when all other gates pass, with proof evidence recorded in the
verdict output; non-Security verdict semantics (exit codes 0/1/2, proposed-verdict and
Confirmed-High rules) byte-identical on existing corpora. Tests cover A1 (fabrication
ignored/rescanned) and A2-artifact-forgery (ignored/rescanned); A2 code-tampering and A3
are documented out-of-scope, not tested-for.

**P20.2 Resolution — scanner trust & target snapshot (supersedes conflicting elements above).**

*Trusted scanner integrity (Workstream A).* In the current deployment model FinalSecurity
and `security_proof.py` would live in user-writable skill trees (repository-local,
`~/.agents/skills`, clean-copy — all owned by and writable by the same uid that runs the
agent; verified on this host: files `dratiux:dratiux`, agent uid 1000). Experiments in
`/tmp/opencode/p20.2/` prove the consequence: a tampered scanner copy (patterns emptied)
exits 0 with a clean report over a secret-bearing target, and `PYTHONPATH` module shadowing
breaks execution (mitigated by `-I` isolated invocation). **Therefore scanner integrity
against A1 cannot be established in the current deployment model, and global installation
outside the repository is not a trust boundary** (same uid). Neither `security_proof.py`
nor a digest check it performs on itself can anchor trust — a digest is meaningful only
when both the expected digest and the checker are protected. Minimum defensible boundary
for a *guaranteed* claim: scanner + proof component installed read-only under a different
OS identity (privileged installer; agent uid has read/execute only), or an equivalently
immutable verified package; a remote attestation service is the only variant that also
moves trust off-machine. Each is a new deployment product surface, not a code tweak.
**Decision:** P21 implements trusted invocation + snapshot binding (below) and records a
mandatory `trust_class` in every proof — `protected` (scanner/proof component not writable
by the agent uid; digest verified by the protected launcher) or `same-uid-unprotected`
(current model). Owner policy decision required: whether READY may be issued from
`same-uid-unprotected` proofs (recommended default: **no** for a guaranteed claim; allow
only as an explicitly-labelled degraded mode if the owner accepts integrity-evidence-only
semantics). Until a protected installation exists, guaranteed-execution language must not
be used for the unprotected class.

*Target snapshot (Workstream B).* Recommended model: **streaming single-read hash-and-scan
+ post-scan reconciliation** (no temp copy, no FS snapshots):
1. Enumerate deterministically (sorted relpaths); classify each discovered candidate with
   an explicit disposition (below) — nothing disappears silently.
2. Open each eligible regular file, capture `fstat` (dev/ino/size/mtime_ns), read bytes
   **once**, SHA-256 those exact bytes, scan that same buffer, record
   `{path, sha256, size, disposition}`. Symlinks: root resolved; in-tree symlinks whose
   resolved target escapes the root are excluded+reported (experimentally today they are
   followed and expand scope); nested git repos excluded+reported (today included);
   non-regular files excluded as `special`.
3. After scanning, re-enumerate and compare: added/removed/changed-stat files →
   `changed` disposition; any changed/unavailable eligible file invalidates completeness.
4. Manifest = canonical JSON (sorted keys, LF, UTF-8): root identity
   (git toplevel/commit/dirty or `tree_digest`), per-file records, scope/policy digest
   (extensions + exclusion policy version), scanner implementation digest (scanner +
   proof-module bytes, computed by the launcher), pattern-set digest, counts
   (discovered/eligible/scanned/unavailable/excluded/changed). Manifest digest binds the
   proof. Residual race (writer mutating in place preserving size/mtime during the
   micro-window) is documented, not claimed away. Portable evidence carries no absolute
   paths (root represented as `.` + git identity/tree digest).

*Completeness (Workstream C).* Every discovered candidate gets a disposition:
`scanned | excluded{extension, git-internal, nested-repo, symlink-escape, special} |
unavailable | changed`. READY requires: eligible ≥ 1, scanned == eligible,
unavailable == 0, changed == 0, all exclusions categorized under the bound policy digest.
Exclusions are **fixed implementation rules** (not user/profile/host-configurable inside
proof scope; `.finalcodeignore` governs agent reading at the FinalCode layer and cannot
shrink scanner scope). Empty eligible scope ⇒ incomplete ⇒ no READY (any profile; only
the pre-existing documented exception path bypasses, recorded as limitation).

*Reassessed guarantees.* Against **A0**: guaranteed (content is data; invocation +
snapshot binding in trusted code). Against **A1**: execution provenance/integrity/
binding/completeness guaranteed **only in `protected` trust class**; in
`same-uid-unprotected` they degrade to PARTIALLY MITIGATED (accidental/lazy forgery
prevented, deliberate scanner replacement undetectable *by that deployment* — the
tampered-scanner experiment). Against **A2**: NOT MITIGATED without a genuinely separate
trust boundary (different-uid protected install also protects scanner integrity vs A2
processes, since they share the *user* uid, not the owner uid — but code-tampering by a
true same-uid-as-owner attacker remains out of scope). Against **A3**: OUT OF SCOPE.
Terminology: call the A1/protected property **trusted invocation provenance**, never
cryptographic authenticity.

**P20.3 Resolution — trust policy & protected installation (supersedes conflicting elements above).**

*Trust classes (owner policy adopted as design constraints).* **Class 0 Unprotected** — scanner/proof/verdict stack writable by the agent uid (all current installs): diagnostic scans allowed; Security PASS **not trusted**; **READY denied** (exit 3, `security_trust_class: unprotected` recorded). **Class 1 Protected Local** — stack in a different-owner, agent-read/execute-only installation, identity digest-verified by the protected launcher: eligible for trusted Security PASS → READY after full proof verification. **Class 2 External Trusted** — separately administered execution service: same eligibility after verification; future extension, not a P21 target. Unknown/missing class ⇒ treated as Class 0 for READY (denied) with explicit reason — never silently upgraded.

*Verdict behavior per class:* Class 0 → diagnostic scan may run, verdict records `security_gate_attested: false`, `security_trust_class: "unprotected"`, READY denied exit 3 (documented exception profiles unchanged: exception recorded, never presented as a scan PASS). Class 1/2 → proof verification as in P20.1/P20.2 + snapshot reconciliation (below); any failure (missing scanner/proof/metadata, unknown class, digest mismatch, inaccessible installation, incomplete scan, target/snapshot mismatch) → exit 3 fail-closed. Diagnostic output is labelled `diagnostic_only: true` and downstream consumers (FinalVerify reports, routing envelopes, harness/deploy inputs) must surface trust class and must not treat `verified`-integrity as trusted Security evidence — FinalVerify's report gains an additive `trust_class` passthrough from the proof it checks.

*Protected installation (minimum defensible model).* The protected set is the whole READY TCB: `verdict.py` decision stack (`validate_findings.py`, `profile_resolution.py`), `security_proof.py`, and `final_security.py` — verdict code itself writable by A1 would defeat scanner protection. Common logical model: **protected root** (owner: OS admin/service identity; agent uid: read+execute only, no write) containing the stack + `install-metadata.json` (interpreter absolute path + digest, component digests, pattern-set digest, policy digest, trust_class, version); **installer authority** = OS administrator (explicit, documented; skills.sh/global skill updates never modify it); **runtime identity** = the caller's uid executing read-only code (no daemon/service account required for Class 1); **upgrade** = admin-only atomic directory swap with metadata re-issue; **uninstall** = admin removal (verdict then fails closed: scanner unavailable).
- *Linux:* root-owned `/usr/local/lib/final-trusted/` (dirs 0755, files 0644 root:root), system interpreter `/usr/bin/python3` (root-owned) invoked `-I -B` with scrubbed env; installer via sudo; symlink resistance via protected-dir ownership + launcher `lstat`/realpath checks. **Feasible today** (design; P21 to implement + test on Linux CI).
- *macOS:* admin-owned (root:admin) under `/usr/local/lib/final-trusted/` or `/Library/Application Support/FinalTrusted/`; installer verifies a real interpreter at install time (the `/usr/bin/python3` CLT stub must be rejected if non-functional) and records its digest; notarization/signing of the installer package is optional defense-in-depth, **not** the trust root (ownership is). Design-only — no macOS host was tested in P20.3.
- *Windows:* admin-owned `Program Files\FinalTrusted\` with ACLs (Administrators/SYSTEM full; Users read+execute; inheritance disabled on the tree), recorded absolute interpreter path with digest, reparse-point rejection at verification. Service identity not required (no daemon). Design-only — no Windows host was tested in P20.3.
Combinations that cannot support Class 1 (no admin provisioning path: locked-down managed devices without install rights, restricted containers) remain Class 0 by construction — diagnostic only, honestly labelled. Cross-platform feasibility beyond Linux is therefore **design-complete but experimentally unverified**, which is why the package status is PARTIALLY RESOLVED rather than READY.

*Trusted launcher & implementation identity.* First protected code to run is the launcher module inside the protected stack, invoked by verdict/router via the metadata-recorded absolute interpreter path: scrubbed environment (no `PYTHONPATH/PYTHONHOME`), `-I -B`, fixed argv, neutral cwd, deterministic scanner path from protected metadata. Before scanning it verifies: interpreter digest, scanner digest, proof-component digest, dependency set (stdlib-only inventory), pattern-set digest, effective config digest — all against the **protected** `install-metadata.json` located via the protected root (expected digests and checker share the protection boundary; self-verification by mutable code is explicitly not proof). Any mismatch/missing metadata → fail closed, no scan trusted.

*Target snapshot & completeness (final policy).* Single-read model (P20.2): enumerate sorted candidates → open safely (root resolved; escaping symlinks excluded+reported; nested repos excluded+reported; non-regular files excluded as `special`) → read bytes **once**, SHA-256 + scan the same buffer → record `{relpath, sha256, size, disposition}` → re-enumerate and reconcile (added/removed/stat-changed ⇒ `changed`). Canonical manifest (sorted keys, LF): manifest_version, target identity (git toplevel/commit/dirty or tree digest; no absolute paths), per-file records, counts (discovered/eligible/scanned/unavailable/excluded/changed), scope-policy digest, scanner + proof implementation digests, pattern-set digest, effective-config digest, trust_class. **READY completeness rule:** trust_class eligible **and** eligible ≥ 1 **and** scanned == eligible **and** unavailable == 0 **and** changed == 0 **and** reconciliation clean **and** all exclusions categorized under the bound policy digest. Verdict-time freshness: the proof component re-enumerates and recomputes the tree/manifest digest immediately before its result is consumed; mismatch → exit 3 snapshot mismatch (residual micro-window between reconcile and verdict write is documented: the verdict attests the state at proof time).

*Distribution consequences.* Ordinary skills (router, harness, review, security-as-diagnostic, deploy) remain same-uid installs; only the READY TCB needs Class 1. `--skill finalcode`-only installs have no sibling scanner ⇒ fail-closed (READY impossible except documented exception profiles) until a protected installation provides one — the protected locator replaces sibling-by-co-location. `--skill final` alone already fails routing honestly today. Clean-copy/global installs are Class 0 by default. Hosts (OpenCode/Claude/Cursor/Codex/Gemini) differ only in how the protected launcher is invoked; no host may downgrade trust_class (enforced by verdict, not adapters).

**P20.4 Resolution — corrected attacker model, complete TCB, snapshot & authorization semantics.**

*Attacker model (corrected, privilege-explicit).* **A0** untrusted repo content (no code
execution). **A1** untrusted AI agent as the ordinary user identity: workspace
read/write, permitted script invocation, arbitrary JSON/args; **cannot** modify
components owned by a different OS principal or the protected installation metadata
(assumption: protected dir is different-owner, agent uid lacks write there).
**A2** arbitrary process as the **same ordinary uid** (no admin): can write everything
that uid owns (workspace, `~/.agents/skills`, registry), execute any user-executable,
set env/PYTHONPATH for its own children — but cannot write different-owner protected
files, impersonate the owner uid, or modify the system interpreter. **A3**
administrator/root-equivalent or host-compromised: out of scope. “Guaranteed” below means
*guaranteed under the stated A1/A2 privilege assumptions*, with mechanism + residual named.

*Complete protected TCB for Class 1* (everything that can influence READY):
`verdict.py` (decision logic incl. OPTIONAL_SECURITY_PROFILES), `security_proof.py`
(invocation + bundle/manifest verification), `final_security.py` incl. its `PATTERNS`,
`validate_findings.py` (schema gate called at `verdict.py:117`), `profile_resolution.py`
(catalog + canonicalization), gate-criteria file **once consumed** (shadow-only until
parity), the launcher entry point, the recorded Python interpreter + stdlib surface it
loads, and protected `install-metadata.json` (digests/trust_class/locator). Non-TCB:
router (caller/orchestrator — chooses target/findings inputs only; binding ensures the
scan matches the chosen target), `envelope_writer.py` (evidence sidecar, not the READY
decision), `health_score.py` (not imported by verdict; scores never gate READY in code),
`artifact_policy.py` (artifact placement, not decision content). Every TCB component:
owner = admin/service identity, agent uid = read+execute only, integrity source =
protected metadata digests verified by the protected launcher **before** execution,
upgrade = admin only, verification failure = fail-closed exit 3. A component left
unprotected (e.g. `profile_resolution.py` editable while `verdict.py` is protected) would
silently reopen the boundary — the P21 install must cover the whole table or downgrade
trust_class accordingly.

*Snapshot guarantees (corrected terminology).* **C1 Byte integrity:** SHA-256 over the
exact in-memory bytes read once = bytes scanned; proves *what was scanned*, not that the
file never changes afterward. **C2 Strategy:** single-read hash-and-scan + post-scan
re-enumeration/stat reconciliation (selected; portable, no copy storage) over immutable
temp-copy (stronger snapshot object, disk/lifecycle cost — deferred fallback) and FS
snapshots (non-portable, rejected as primary). **C3 Concurrency:** modification *during*
read → torn capture possible, detected when post-scan stat/digest reconciliation
disagrees; immediately after read → verdict-time reconciliation (below) detects;
replacement between enumeration and open → content actually opened is what is hashed
(path-set identity + recorded dev/ino; a swapped-in different file is scanned honestly
under that path, and re-enumeration catches set changes); symlink substitution → lstat +
open + fstat dev/ino comparison, escapes excluded; directory replacement → root/total
reconciliation mismatch; reparse points (Windows) → treated as symlinks, rejected at
verification (design-level, untested). **C4 READY semantics (preferred interpretation
adopted):** READY means *the manifest bytes were scanned successfully* **and**
*the target still matches the manifest at verdict acceptance* — proof component
recomputes the tree/manifest digest immediately before the decision is consumed;
mismatch → exit 3. Residual window between reconciliation and verdict-artifact write is
documented (verdict attests the reconciliation instant); no atomic-snapshot claim is made.

*`security_exception` resolution (Workstream D).* Authority: the capability-local profile
contract — `core/certification-profiles.md` lists Security under **Optional Gates** for
Library, CLI, Open Source, Internal Tool, Experimental; `verdict.py:80`
(`OPTIONAL_SECURITY_PROFILES`, comment cites that catalog) mirrors exactly those five and
`:284-287` rejects the exception for all other profiles. Semantics preserved exactly: it
*bypasses the execution requirement* for those profiles (applicability exception), does
**not** produce Security PASS (`security_gate_attested: false`), is recorded in verdict
output (`security_exception`, `:310`) + limitation text, can authorize READY only because
no trusted PASS is claimed, and FinalVerify does not interpret it (grep: absent from
verify code/specs — it verifies envelopes, not verdict artifacts). An unprotected
diagnostic result combined with an exception remains **BYPASSED**, never PASS. New
property names: `PASS | NOT_APPLICABLE (gate-criteria applicability, non-Security gates) |
BYPASSED (exception) | MISSING_EVIDENCE | INVALID_EVIDENCE | FAIL` — Security uses
PASS/FAIL/BYPASSED/MISSING/INVALID only.

*Authorization truth table (final model):* trusted proof ✓ + complete ✓ + snapshot match
✓ + no Critical-Security blocker → READY (exit 0/1 by existing proposed/High rules);
trusted proof ✓ + Critical Security blocker → NOT READY (2); proof FAIL result (scan ran,
security result fail) → contradiction unless NOT READY (existing); missing/invalid/
unprotected/unknown-class/stale/wrong-target/incomplete/snapshot-mismatch → exit 3;
exception profile + exception string + no blocker → READY with `BYPASSED` recorded
(exit 0/1 by existing rules); legacy attestation-only → exit 3; legacy envelope via
FinalVerify → integrity verdict only, never READY authorization.

**P20.4.1 Resolution — exception semantics & snapshot claim (normative for P21).**

*Exception authority (FACT).* The bypass is contract-backed by the capability-local
profile contract, not by P20 proposals: `core/certification-profiles.md` lists Security
under **Optional Gates** for exactly Library, CLI, Open Source, Internal Tool, and
Experimental (lines 128/139/150/161/172), and `verdict.py:80`
(`OPTIONAL_SECURITY_PROFILES`, comment citing that catalog) mirrors those five.
Existing semantics, preserved exactly: a non-empty `security_exception` string is honored
**only** for those profiles (`verdict.py:284-287` rejects it elsewhere, self-tested);
it bypasses the *execution-evidence requirement* (applicability), records
`security_gate_attested: false` + the exception string + a limitation, and never claims a
scan; Confirmed Critical Security **blockers still win** (checked before the READY branch).
It appears in no envelope/verify contract (grep = 0 in `specs/final/**` +
FinalVerify) — it lives only in the verdict artifact. Security states are therefore:
`PASS` (trusted proof) · `FAIL` (scan ran, result fail / blocker) · `BYPASSED` (exception
honored) · `NOT_APPLICABLE` (gate-criteria applicability, non-Security gates only) ·
`MISSING_EVIDENCE` · `INVALID_EVIDENCE`. BYPASSED ≠ PASS under all circumstances;
Class 0 diagnostic evidence combined with an exception remains BYPASSED (diagnostic is
recorded separately, never read as PASS). *Design rule (PROPOSAL, fail-closed): presenting
an invalid proof blocks fallback to bypass* — invalid evidence exits 3 rather than being
laundered into an exception.

*Exception truth table* (Security state / trust state → verdict outcome):
1. Mandatory + Class 1 + valid proof → PASS/trusted → READY-eligible (existing rules).
2. Mandatory + Class 0 (any diagnostic) → MISSING_EVIDENCE-class denial → exit 3.
3. Mandatory + missing proof → exit 3.
4. Optional + approved bypass (no proof presented) → BYPASSED → READY-eligible (blockers still win).
5. Optional + Class 0 diagnostic + approved bypass → BYPASSED (diagnostic recorded, not PASS) → READY-eligible.
6. Optional + **invalid** proof presented + bypass → INVALID_EVIDENCE → exit 3 (no fallback).
7. Optional + no bypass + missing proof → exit 3.
8. Non-optional profile + bypass attempt → exit 3 (existing behavior, self-tested).

*Temporal semantics (T0–T6) and READY claim.* T0 enumeration · T1 single-read
hash+scan per file · T2 post-scan reconciliation (set/stat/digest compare) · T3 proof
verification (bundle hashes, bindings, completeness) · T4 final target reconciliation
(recompute tree/manifest digest immediately before consumption) · T5 verdict artifact
creation · T6 later consumption. **Exact claim:** *“READY attests that the exact manifest
bytes were scanned successfully and that the target still matched the manifest at T4;
it does not assert the target's state at or after T5/T6.”* Properties: (1) byte-level
integrity — digest over bytes actually read/scanned; (2) post-scan consistency —
T2 detects changes during the scan window; (3) verdict-time binding — T4 recompute
detects changes between T2 and acceptance; (4) residual race — changes between T4 and
T5 (in-process, no filesystem ops in between except artifact write) are documented, not
eliminated; (5) post-verdict changes never retroactively falsify the T4 attestation,
but historical proof is **not** evidence of current state at T6. **Historical-consumption
policy:** a consumer treating a past verdict/proof as evidence of *current* target state
MUST revalidate (recompute the manifest digest against the present target via the proof
module's bundle-verify path); absent revalidation it is historical evidence only.
No atomic-snapshot claim is made at any point.

**P20.4.2 Resolution — authorization branch separation (supersedes any single-formula reading of P20.4.1).**

*Branch A — Trusted Security PASS.* Requires ALL of: security mandatory **or** optional without an approved bypass being invoked; trust class eligible (1/2); valid proof; snapshot valid at T4; completeness passed; no Critical Security blocker; plus all existing non-Security verdict requirements. Security state = `PASS`. No other path yields PASS.

*Branch B — Approved Security BYPASS.* Requires ALL of: profile ∈ {Library, CLI, Open Source, Internal Tool, Experimental}; explicit non-empty approved `security_exception`; no Critical Security blocker; existing non-Security verdict requirements pass. Security state = `BYPASSED`; proof and snapshot are **not required** (no scan performed) — a Class 0 diagnostic scan may additionally exist and remains diagnostic-only, never PASS. Branch B establishes no trusted execution, provenance, or snapshot validity; READY eligibility exists only to the extent the existing profile contract + implementation already authorize it (self-tested Library case), recorded in the verdict artifact (`security_gate_attested: false`, exception string, limitation). Branches are never combined: Branch A proof requirements never apply to Branch B, and Branch B never satisfies Branch A.

*Row 6 evidence (FACT vs PROPOSAL).* Existing implementation: malformed attestation **shape** blocks the exception path unconditionally — `validate_inputs` runs `_validate_attestation_shape` before exception logic; reproduced: `{"gates": "not-a-list", "security_exception": "static site"}` on Library → exit 3, and non-string exception → exit 3, while the valid bypass control → READY with `attested: false`. No proof artifact exists today, so **invalid-proof-plus-bypass is unspecified by contract**. Alternatives: (i) *fail-closed* — presented-but-invalid proof blocks bypass fallback (exit 3; consistent with shape-validation precedent; prevents laundering broken evidence); (ii) *bypass-independent* — ignore invalid proof under an authorized bypass, recording a limitation (diverges from current shape-blocking precedent; silently discards a tamper signal). **Classification: OWNER DECISION REQUIRED** — (i) is the recommended PROPOSAL on fail-closed precedent, not established policy. P21 must not implement row 6 until the owner chooses.

*Revalidation (Workstream C).* **Historical bundle verification** proves only internal consistency of stored evidence (hashes vs recorded digests) — never current target state. **Current-state revalidation** is a distinct, new verification event: re-enumerate the present target, recompute its manifest under the same deterministic rules, and compare digests; inaccessible/incomplete/mismatched ⇒ no current-state equivalence. Revalidation neither alters nor retroactively invalidates the historical T4 attestation; it produces a new attestation at its own T4'. No atomic snapshot is claimed in either mode.

*Corrected truth table* (Applicability / State / Trust / Proof / Snapshot → outcome): 1 Mandatory+Class1+valid → PASS/trusted/proof✓/snapshot✓ → READY-eligible (FACT contract+design). 2 Mandatory+Class0 → MISSING(trusted) / unprotected / diagnostic-only → exit 3, READY denied (FACT policy P20.3). 3 Mandatory+missing proof → MISSING_EVIDENCE → exit 3 (FACT existing). 4 Optional+bypass+no proof → BYPASSED/n-a/not-required/not-required → READY-eligible iff no blocker (FACT existing, self-tested). 5 Optional+bypass+Class0 diagnostic → BYPASSED (diagnostic recorded, ≠PASS) → READY-eligible iff no blocker (FACT existing semantics; diagnostic recorded separately). 6 Optional+bypass+**invalid proof presented** → INVALID_EVIDENCE → **OWNER DECISION REQUIRED** ((i) exit 3 recommended / (ii) BYPASSED ignoring proof). 7 Optional+no bypass+missing proof → MISSING_EVIDENCE → exit 3 (FACT existing). 8 Unauthorized profile+bypass → exit 3 (FACT existing, self-tested).

**P20.5 Consolidation (owner decision incorporated).** Row 6 is now **OWNER APPROVED —
P20.4.2 ROW 6 — FAIL-CLOSED INVALID PROOF**: an approved `security_exception` does not
authorize ignoring an invalid supplied proof; invalid proof → `INVALID_EVIDENCE`, exit 3,
READY denied, reason recorded, no fallback to BYPASSED (applies to the future proof-aware
implementation; runtime behavior unchanged in P20.5). Final model: Branch A (PASS) and
Branch B (BYPASSED) as defined in P20.4.2, with Branch B additionally requiring *no invalid
proof supplied*; optional+bypass+valid Class 1 proof → Branch A PASS (exception not
invoked); malformed proof shape → INVALID_EVIDENCE exit 3 (consistent with existing
shape-validation precedent). Authoritative consolidated register + traceability:
[Decision Register](../decision-register.md). Cross-platform protected-install validation
(macOS/Windows) remains DEFERRED work (D-12), not a blocker to this design's approval.

**Owner-direction alignment (P20.1 follow-up).** The trusted execution responsibility sits
in a **dedicated proof component** — `skills/finalcode/scripts/security_proof.py` — not
inside `verdict.py`'s decision logic: the module resolves the bound target, invokes the
sibling scanner, and verifies the bundle; `verdict.py` consumes only its
typed result (valid / invalid-reason), and the router reaches it through the normal
verdict invocation. This keeps one decision authority while avoiding embedding scanner
orchestration in the verdict calculator. Scanner resolution is deterministic and
non-overridable: sibling `<skills-root>/finalsecurity/scripts/final_security.py` derived
from the proof module's own location; **no environment override and no PATH search**
(caller-controlled paths would reopen A1 forgery). If the sibling scanner is absent
(e.g. a `--skill finalcode`-only install), proof verification fails closed with
“scanner unavailable” (exit 3) — READY then requires installing FinalSecurity too, or the
existing documented exception for optional-security profiles. This is the honest cost of
the guarantee and an explicit owner decision point.

The **registry is default-off and audit-only**: enabled only by explicit operator
configuration, written best-effort (append failure = recorded limitation, never a proof
failure), retained solely for cross-run forensic history. The system is fully safe
without any persistent registry state because trusted invocation re-derives evidence
every run.

**Narrow guarantee (exact scope of the claim):** *When a READY verdict is produced under
attacker level A0/A1, the installed verifier code executed the scanner over the bound
target (resolved root + git/tree identity + completeness floor) in that run, and the
evidence bundle hashes verify.* Nothing stronger is claimed: no authenticity against
same-uid code tampering (A2) or privileged compromise (A3), no completeness beyond the
declared scan scope, no freshness for offline bundles presented without invocation.

**A2 feasibility (assessed, not assumed):** a genuinely separate boundary would require a
differently-privileged executor — dedicated service account + daemon/helper (privileged
installer, lifecycle/patching burden, breaks the copy-a-skills-tree distribution model),
OS-keychain-held signing keys (interactive unlock; agent can invoke the signing oracle
while unlocked and read/export same-uid key material), or hardware tokens
(cost/availability per user). None is available in the current deployment model, and a
same-uid subprocess or permission bits do **not** create one. A2 protection is therefore
explicitly **not** claimed; the design prioritizes the defensible A1 guarantee.

## Context
`verdict.py` accepts caller-written attestation JSON as proof the Security Gate ran
(`_security_attestation`, `verdict.py:156-174`). Reproduced: hand-written
`{"gates":[{"name":"security","result":"pass"}]}` on empty findings → `READY TO SHIP`
exit 0 with no scan. FinalVerify accepts fabricated envelope+report bundles whose hashes
are self-consistent (integrity ≠ authenticity). Router-integrated flow is sound (fixed-argv
script invocation); the standalone attestation path is not.

## Problem
A declared result is mistaken for verified execution. Any model/caller can obtain READY
without FinalSecurity ever running, and no target/freshness/completeness binding exists.

## Options considered
- **A. Hash-linked bundles only** (stricter shape checks). Rejected as sufficient: forged
  bundle reproduction shows self-consistent hashes prove only internal consistency.
- **B. Trusted execution receipt** (`final.security-proof/1` emitted by scan code path,
  verdict recomputes digest + cross-checks bindings). Raises fabrication cost, binds
  target/commit/run; still forgeable by a determined local code-executor (accepted residual).
- **C. Local execution registry** (hash-chained append-only log of completed scans).
  Adds cross-run audit/replay evidence; persistence/concurrency costs; still locally
  forgeable. Adopted in minimal form alongside B.
- **D. Signed attestation** (machine-local key). Provides authenticity; key lifecycle
  (generation, storage, rotation, CI use, multi-host distribution) is disproportionate
  for a single-user local tool. Rejected now; revisit if hosted/multi-tenant execution
  is ever introduced.

## Decision (proposed)
Adopt **B + C-minimal**, enforced in the shared engine:
1. `verdict.py` no longer accepts self-attestation shapes for READY (legacy shape → exit 3
   migration error). Router passes only engine-generated proof bundles internally.
2. `final_security.py` emits a proof object (envelope `outputs`): capability, run_id,
   resolved target root, git commit + dirty, report SHA-256, files_scanned,
   observations/limitations counts, pattern-set digest, scanner version, start/end times.
3. Scan appends a hash-chained entry to a local registry (default
   `~/.local/share/final/security-registry.jsonl`); verdict requires registry match when a
   registry is configured (standalone CLI default: required unless `--allow-unregistered-proof`
   explicit, recorded as limitation — exact flag semantics fixed in P21 design review).
4. Verdict verifies: schema, report digest, proof↔envelope↔report run_id agreement,
   target root + commit/dirty agreement with the audited target, `files_scanned > 0`,
   no undisclosed `unavailable` limitations on in-scope files, freshness (same routed run
   via embedded run_id, or commit+clean binding standalone).
5. `security_exception` preserved only for `OPTIONAL_SECURITY_PROFILES`, always recorded.

## Rationale
Smallest change that eliminates the accidental/hallucinated-attestation class (the
realistic failure), detects tampering/replay/wrong-target/incompleteness, and keeps one
verdict authority in shared code. Signing buys authenticity only against an attacker the
local trust model already excludes.

## Consequences
Standalone attestations break (intentional, fail-closed with migration message); router
flow unchanged externally; `final.envelope` gains a proof output reference (additive).
Exit codes: 0/1/2 verdict semantics unchanged; proof failures are exit 3 (integrity).

## Alternatives rejected
A (insufficient, reproduced), D-now (disproportionate key infrastructure), doing nothing
(READY without security evidence is a correctness defect, not a preference).

## Security implications
Integrity ✓, target binding ✓, freshness ✓ (run/commit binding), completeness floor ✓,
authenticity ✗ beyond local-user trust (documented residual). No new network/key surface.

## Compatibility implications
Envelope additions are additive (new `outputs` ref + new artifact type
`final.security-proof/1` requires a registry entry — contract change, see impact matrix).
Legacy envelopes remain verifiable by FinalVerify (hash checks unchanged); only
*verdict READY* requires proof. Historical artifacts stay valid evidence of their time.

## Verification criteria (P21)
Hand-written attestation → exit 3; forged bundle → exit 3; wrong-target/commit proof →
exit 3; empty/incomplete scan proof → exit 3; router flow still READY exit 0 end-to-end;
19 self-tests + chain green; verdict byte-identity preserved for proof-valid runs.
