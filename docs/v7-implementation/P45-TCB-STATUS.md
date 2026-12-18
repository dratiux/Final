# P45 TCB Status

**Status: `IMPLEMENTATION_VALIDATED_LIVE_PENDING`** (existing protected installation verified; privileged reinstall/rollback pending administrator).

## 1. Freshness against current sources

| Item | Result |
|---|---|
| Changes to the five trusted components since P44 verification | **None** (`git log f61e403..HEAD -- verdict.py security_proof.py validate_findings.py profile_resolution.py final_security.py` → 0 commits) |
| Changes to `scripts/install-trusted.py` since P44 | **None** |
| Installed component digests vs current sources | All five match |
| Interpreter path/digest | `/usr/bin/python3`, digest matches the installed metadata |
| Class 1 classification | `install-trusted.py verify` → `{"ok": true, "trust_class": "protected", "reasons": []}` |
| Root ownership/permissions | uid 0, mode `0755`, no group/other write; components uid 0, `0644` |
| Metadata location | `/usr/local/lib/final-trusted/install-metadata.json` |

Evidence is not stale: the protected installation's recorded digests equal the current source bytes, and no trusted component or installer logic changed in P44 or P45.

## 2. Implementation validation

- Dry-run resolves all five migrated source paths and the metadata write.
- Unprivileged install/upgrade/rollback exercised in an isolated sandbox in P44 (correctly Class 0 there).
- Installer unit tests cover refusal, digest classification and rollback metadata.

## 3. Not executed (administrator)

```bash
sudo python3 scripts/install-trusted.py install --upgrade
sudo python3 scripts/install-trusted.py verify
# expected: exit 0, Class 1, five digests + interpreter verified,
#           root-owned 0755, metadata at /usr/local/lib/final-trusted
sudo python3 scripts/install-trusted.py rollback   # only on verification failure
```

No privileged operation was attempted; no password was requested or handled. The administrator procedure is reproducible and its expected evidence is defined.

## 4. Why not `LIVE_VALIDATED_CURRENT_SOURCES`

The current installation is live-verified, but a **fresh privileged install/upgrade/rollback at the migrated paths** has not been executed. Labelling the whole migration live-validated would overstate the evidence. The honest class is implementation-validated with the live (administrative) step pending.
