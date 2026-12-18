# P40 Report — Capability Migration and Retirement

**Status: VERIFIED for code, tests and structure. One owner-only item remains: live privileged TCB installation validation.**

## 1. Final ownership map (no functionality dropped)

| Legacy identity | New owner | Evidence |
|---|---|---|
| FinalCode discovery engine | `skills/final-discovery/scripts/discovery.py` + `references/discovery.md` | Stage self-test + engine self-test |
| FinalCode verdict/health/findings/report/profile/envelope/gate/security-proof/artifact-policy | `skills/final/scripts/engines/` (Final shared infrastructure) | All engine self-tests pass |
| FinalCode knowledge base (52 core + 26 references) | `skills/final-verification/references/audit-core/` and `audit/` (internal reference) | Files preserved by `git mv` |
| FinalCode plugin-SDK docs | `skills/final-architecture/references/plugin-sdk/` (historical) | Preserved |
| FinalCode evals/fixtures | `skills/final-verification/evals/` | Preserved |
| FinalCode SKILL specification | `skills/final-verification/references/legacy/finalcode-SKILL.md` | Preserved as internal history |
| FinalSecurity scanner | `skills/final/scripts/engines/final_security.py` | Self-test passes |
| FinalVerify replay | `skills/final/scripts/engines/final_verify.py` | Self-test passes |
| FinalReview change-set review | `skills/final/scripts/engines/final_review.py` | Self-test passes |
| FinalHarness control evaluation | `skills/final/scripts/engines/harness.py` + `controls.json` | Self-test passes; governance remains separate |
| FinalDeploy release preparation | `skills/final/scripts/engines/final_deploy.py` | Self-test passes; `--execute` refused |
| `/finalcode` command | Retired | Files removed from `.opencode/` and hosts |
| Six companion SKILL identities | Retired | `skills/*/SKILL.md` count is exactly 9 |

Exactly nine `SKILL.md` files remain: `final` plus the eight `final-<stage>` skills.

## 2. TCB migration

`scripts/install-trusted.py` now sources the trusted stack from:

```
skills/final/scripts/engines/verdict.py
skills/final/scripts/engines/security_proof.py
skills/final/scripts/engines/validate_findings.py
skills/final/scripts/engines/profile_resolution.py
skills/final/scripts/engines/final_security.py
```

Verified:

- `python3 scripts/install-trusted.py install --dry-run` → `{"ok": true, "dry_run": true, ...}` resolving all five sources and the metadata write.
- The installer's refusal and digest/classification behavior is covered by its existing unit tests (injected euid; no `sudo`).
- No password was requested or handled.

**Outstanding owner-only validation (cannot be executed by the agent):**

```bash
sudo python3 scripts/install-trusted.py install
sudo python3 scripts/install-trusted.py verify
# expected: exit 0, five component digests + interpreter digest verified,
#           Class 1 (protected) classification, metadata written under /usr/local/lib/final-trusted
sudo python3 scripts/install-trusted.py rollback   # only if validation fails
```

Until the owner runs this, the protected TCB migration is **not** claimed complete, and the release remains blocked on it.

## 3. Runtime namespace end state

- Canonical: `FINAL_OUTPUT_DIR`, `~/.final/reports`, `$XDG_DATA_HOME/final`, `~/.local/share/final`, `~/Library/Application Support/final`, `%LOCALAPPDATA%\final`, `%USERPROFILE%\AppData\Local\final`, `…/final/delivery`.
- Legacy `$FINALCODE_OUTPUT_DIR` is a one-major read fallback; `~/.finalcode/**` and `.finalcode/` are recognized but never auto-migrated.
- Envelope producer identity for new runs: `final.verification`; product version `7.0.0`.

## 4. Verification evidence

| Check | Result |
|---|---|
| All Python self-tests (39 scripts across skills + engines + engine tests) | pass |
| Plugin suite | 14/14 pass |
| Skill integrity over all nine skills | `ok: true`, 0 errors |
| Stage registry | 8 stages OK |
| Host surface generation `--check` | 27 files OK |
| Spec drift + adversarial drill | PASS; 25/25 detected |
| Benchmark structural regression | PASS |
| Tiny-app executable pipeline | PASS |
| ADR-004 candidate gate | `NO CANDIDATE TO CHECK` (exit 0) |
| Installer suite | pass (five hosts, journal, rollback, uninstall) |
| TCB installer dry-run | pass |

## 5. Residual limitations

- Live protected TCB install/verify/rollback is owner-only (needs admin).
- `skills/finalcode/`, `skills/finaldeploy/`, etc. may still exist locally with ignored files (`__pycache__`, `evals/iteration-2/`); they are empty of tracked files and not part of the release.
- The historical knowledge documents under `final-verification/references/audit*` are preserved verbatim and excluded from live-doc integrity checks (they reference pre-migration paths by design).
