# P46 Report — Final Approval Binding and Release Subject Consistency

**Status: VERIFIED**

## 1. Results

| Exit criterion | Result |
|---|---|
| Git ancestry proven | Yes: `f61e403` ⊂ `9cfcd81` ⊂ `452c461` = HEAD, linear `main` |
| Release commit unambiguous | `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb` — the last commit that changed a distributable artifact |
| Both digest roles explained | Yes (§2) |
| Approval binding deterministic and tested | Yes (`release_evaluator --self-test`: commit/evidence/controls/checklist/policy mismatches, missing fields, superseded subject, mixed evidence, replay, post-approval mutation) |
| TCB publication applicability resolved | Yes: not a contractual publication condition; current live evidence is fresh; privileged reinstall is optional maintenance |
| No stale or mixed release evidence | Confirmed: all post-release changes are internal reports; the subject digest was independently reproduced |

## 2. Digest roles (summary)

- **Release subject digest** `sha256:e69464e7…80688df1`: SHA-256 over canonical `{release, artifacts[266], version_sync[11]}`. It is what the evidence and manifest hashes bind to.
- **Approval subject digest** `sha256:c3eb25e6…c6a930fbb`: `subject_digest()` of `[{path: "final.release-subject/7.0.0", sha256: <release subject hex>}]`. Each approval record carries this value.
- They differ by design; the second is derived from the first. No value was silently replaced.

## 3. TCB

`IMPLEMENTATION_VALIDATED_LIVE_PENDING` for the privileged reinstall/rollback operation only. The live protected installation is Class 1 and its digests match the current sources, so it is not a v7.0.0 publication blocker. Any trusted-component change voids this.

## 4. Post-release changes

`9cfcd81..452c461`: 9 internal report files, all manifest-excluded, zero release impact (proven by an identical recomputed subject digest).

## 5. Policy for later phases

If P47-P52 changes any shipped artifact, the release commit, manifest, evidence, binding digests and any approval records must all be regenerated. No approval may be carried to a changed subject.

## 6. Outputs

- `P46-GIT-AND-COMMIT-AUDIT.md`
- `P46-DIGEST-BINDING-AUDIT.md`
- `P46-TCB-RELEASE-DEPENDENCY.md`
- this report
