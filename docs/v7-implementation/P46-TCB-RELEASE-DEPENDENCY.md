# P46 TCB Release Dependency

**Status: RESOLVED.** No privileged protected-installation operation is required for v7.0.0 publication on the current evidence. Any change to a trusted component or the installer voids this determination.

## 1. Is privileged validation a mandatory publication condition?

Inspected the actual release contracts and evaluator:

- `specs/final/delivery/1.delivery.md`: DL-A1…A6 and the checklist DL-C1…DL-C6 do **not** include a TCB item.
- `specs/final/release/1.release.md`: the release decision conditions are manifest, verification evidence, controls, version sync, public consistency, commit binding, checklist and owner approvals. No TCB item.
- `release_evaluator.py`: implements exactly those conditions.
- `scripts/install-trusted.py`: the protected installation is a separate administrative facility consumed by the security engine at runtime.

Therefore privileged installation is **not a contractual publication condition**. It is an operational security prerequisite whose *current state* is what matters.

## 2. Is the existing evidence sufficiently fresh?

| Question | Evidence |
|---|---|
| Did trusted components change after the last live verification? | No: `git log f61e403..HEAD` over the five components → 0 commits; also 0 in P45 |
| Did installer logic change? | No |
| Did interpreter identity change? | No: `/usr/bin/python3`, digest matches installed metadata |
| Is the protected installation intact? | Yes: live read-only `verify` → `{"ok": true, "trust_class": "protected", "reasons": []}` |
| Do installed digests match current sources? | Yes: all five components match `build_metadata(repo, sys.executable)` |
| Ownership/permissions | Root-owned `0755`; components `0644`; no group/other write |

Because the installed protected stack already contains the exact current source bytes and is verified Class 1, a fresh privileged reinstall would be a no-op. It is not required to establish that the release's trusted components are the validated ones.

## 3. Classification

`IMPLEMENTATION_VALIDATED_LIVE_PENDING` is retained for the *reinstall/rollback operation*, which remains an optional post-release administrative maintenance action. It is **not** a release blocker on the current evidence. This is a determination based on freshness, not a weakening of the TCB requirement:

- If any trusted component or `install-trusted.py` changes before publication, revalidate and rerun the determination; a privileged upgrade becomes required.
- If the live `verify` fails or the installation is missing, publication is blocked until the administrator reinstalls.

## 4. Administrator procedure (unchanged, reproducible)

```bash
sudo python3 scripts/install-trusted.py install --upgrade
sudo python3 scripts/install-trusted.py verify
# expected: exit 0; Class 1; five component digests + interpreter digest verified;
#           root-owned 0755 directory; 0644 components; metadata at
#           /usr/local/lib/final-trusted/install-metadata.json
sudo python3 scripts/install-trusted.py rollback   # only if verification fails
```

No privileged command was executed in P46. No password was requested or handled.
