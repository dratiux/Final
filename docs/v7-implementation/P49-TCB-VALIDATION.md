# P49 TCB Validation

**Status: `IMPLEMENTATION_VALIDATED_LIVE_PENDING`** for the privileged reinstall/rollback operation.
**Publication dependency:** resolved as **not required** on current evidence (`P46-TCB-RELEASE-DEPENDENCY.md`).

## 1. Current protected installation (live, read-only)

| Check | Result |
|---|---|
| `install-trusted.py verify` | `{"ok": true, "trust_class": "protected", "reasons": []}` (exit 0) |
| Five component digests vs current sources | all match (`verdict.py`, `security_proof.py`, `validate_findings.py`, `profile_resolution.py`, `final_security.py`) |
| Interpreter | `/usr/bin/python3`, digest matches installed metadata |
| Root ownership/permissions | uid 0, mode `0755`, no group/other write |
| Component ownership/permissions | uid 0, mode `0644` |
| Metadata | `/usr/local/lib/final-trusted/install-metadata.json` |
| Trusted sources changed since verification | none (0 commits since `f61e403`) |
| Installer logic changed | none |

## 2. Implementation validation (non-privileged)

- Dry-run resolves all five migrated sources and the metadata write.
- Isolated sandbox exercise (P44): install → upgrade (`.prev`) → rollback, correctly Class 0 in the sandbox.
- Installer unit tests: refusal, digest classification, rollback metadata.

## 3. Not validated (administrator)

A fresh privileged `install --upgrade` / `verify` / `rollback` on the protected root. Exact procedure and evidence template: `P46-TCB-RELEASE-DEPENDENCY.md` §4 and `P44-TCB-VALIDATION.md` §4.

## 4. Classification rules

- Sandbox install ≠ production protected installation.
- The live `verify` is real live evidence for the current installation.
- No privileged command was run; no password was handled.
