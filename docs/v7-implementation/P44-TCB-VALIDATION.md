# P44 TCB Validation

**Status: `IMPLEMENTATION_VALIDATED_LIVE_PENDING`**
**Reason for the pending part: administrative access (`sudo`) is unavailable and not authorized in this environment.**
**Never claimed: a fresh privileged install/upgrade/rollback at the migrated paths.**

## 1. Inspected

| Item | Finding |
|---|---|
| Installer | `scripts/install-trusted.py` (210 lines) |
| Trusted components | `verdict.py`, `security_proof.py`, `validate_findings.py`, `profile_resolution.py`, `final_security.py` |
| Source paths | Migrated to `skills/final/scripts/engines/…` |
| Destination | `/usr/local/lib/final-trusted` |
| Interpreter identity | `sys.executable` path + SHA-256 recorded in install metadata |
| Ownership/permissions | Root-owned directory `0755`, files `0644`, no group/other write; agent read/execute only |
| Digest verification | Every component digest compared by the installed classifier and by metadata |
| Rollback | `.prev` backup + `rollback` command gated on root |
| Existing state | A protected installation exists (created 2026-12-17) |

## 2. Live, read-only evidence (actually executed)

| Check | Command | Result |
|---|---|---|
| Protected classification | `python3 scripts/install-trusted.py verify` | `{"ok": true, "trust_class": "protected", "reasons": []}` exit 0 |
| Five component digests | metadata vs current sources via `build_metadata()` | **all five match** (`verdict.py`, `security_proof.py`, `validate_findings.py`, `profile_resolution.py`, `final_security.py`) |
| Interpreter digest | installed metadata vs current `sys.executable` | match (`/usr/bin/python3`, digest `2f02aa4f93265e0a…`) |
| Root ownership | `os.lstat('/usr/local/lib/final-trusted')` | owner uid 0, mode `0o755`, not group/other writable |
| Component ownership | `os.lstat` per component | root-owned, mode `0o644` |
| Metadata location | file read | `/usr/local/lib/final-trusted/install-metadata.json` |

This establishes the required evidence for the **existing** protected installation: Class 1, five verified component digests, interpreter verified, correct ownership/permissions, metadata at the canonical path, successful verification. It also proves the migrated source paths produce identical metadata to the live installation (the files moved by `git mv` without byte changes).

## 3. Isolated non-privileged exercise (never touching the protected root)

In `/tmp/opencode/p44-tcb/` with `allow_unprivileged_test=True`:

| Step | Result |
|---|---|
| Install | ok (test mode; ownership not changed) |
| Upgrade | ok; `.prev` created |
| Rollback (`euid=0` gate, renames only) | ok; restored the previous tree |
| Verify after rollback | `unprotected` with same-uid ownership reasons (correct and honest: Class 1 requires root ownership) |

The protected root was re-verified afterwards: still `protected`.

## 4. Not performed (administrator)

- Fresh `install`/`--upgrade` of the protected root from the migrated paths.
- `rollback` of the real protected root.

Procedure for the owner/administrator:

```bash
sudo python3 scripts/install-trusted.py install --upgrade
sudo python3 scripts/install-trusted.py verify
# expected: exit 0
#   {"ok": true, "trust_class": "protected", "reasons": []}
# plus: five component digests verified, interpreter digest verified,
#       root-owned 0755 directory, 0644 components, metadata at
#       /usr/local/lib/final-trusted/install-metadata.json
sudo python3 scripts/install-trusted.py rollback   # only if verification fails
```

Evidence capture template:

```
command: sudo python3 scripts/install-trusted.py install --upgrade
exit: <code>
output: <verbatim JSON>
command: sudo python3 scripts/install-trusted.py verify
exit: <code>
output: <verbatim JSON>
```

## 5. Defects found

None in the installer during this inspection. The path migration preserves digests exactly; the only privileged operation left is the live reinstall/rollback exercise.
