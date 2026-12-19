# P57 Branding Audit

## 1. Canonical logo

| Check | Result |
|---|---|
| Path | `assets/final-logo-dark.png` (exactly as approved) |
| Exists | Yes (untracked at entry; added in P57) |
| Format | Valid PNG: signature + IHDR verified |
| Dimensions | 735 × 76, 8-bit RGBA, non-interlaced |
| Size | 17,506 bytes |
| Source | Owner-provided in the working environment; **not generated, redrawn, recolored or overwritten** |
| External dependency | None; local relative path |
| README usage | `<img src="assets/final-logo-dark.png" alt="Final" width="468" />` inside the repository link |
| Tracked | Yes (`git add` in P57) |

## 2. Removed assets (17 files)

`assets/branding/` (16 PNGs):
- `branding/final/`: `logo-dark.png`, `logo-light.png`, `master-logo-dark.png`, `master-logo-light.png`
- `branding/capabilities/finalcode/`: `logo-dark.png`, `logo-light.png`
- `branding/capabilities/finaldeploy/`: 2
- `branding/capabilities/finalharness/`: 2
- `branding/capabilities/finalreview/`: 2
- `branding/capabilities/finalsecurity/`: 2
- `branding/capabilities/finalverify/`: 2

Plus `assets/finalcode-logo.svg` (obsolete logo, unreferenced).

Stage-specific logos: none existed for the eight stages, and none remains. Stage identity is carried by names, commands, contracts and descriptions. Functional UI icons are unaffected (none were stage logos).

## 3. Migration of required content

Inventory showed the only product use of `assets/branding/` was the README hero (master light/dark logos). It now uses the canonical logo. No workflow, packaging or release process referenced the directory (verified by repository-wide search). Nothing else was required, so nothing else was migrated.

## 4. Repository-wide reference audit

- `README.md`: migrated to the canonical path.
- Active surfaces (`docs/` public pages, `.github/`, `hosts/`, `.opencode/`, plugin metadata, `skills/*/SKILL.md`): no obsolete logo references.
- Historical/internal records (`docs/p20/`, `docs/p32/`, `docs/v7-implementation/`, `docs/internal/`, `archive/`) retain mentions as historical evidence; they are not active product surfaces and were preserved.
- `assets/` now contains exactly one file: the canonical logo.

## 5. Automated enforcement

`scripts/check-branding.py` (stdlib, `--self-test`) verifies: canonical PNG validity, single-logo assets directory, absence of any `branding/` directory, absence of stage-specific logo files, README reference validity and no obsolete logo references on public surfaces. It is wired into CI. Current result: `single-brand identity OK`.

## 6. Acceptance criteria

| Criterion | Status |
|---|---|
| Canonical logo exists and is valid | PASS |
| Canonical logo referenced correctly | PASS |
| No stage-specific logo assets | PASS |
| `branding/` no longer exists | PASS |
| No broken/obsolete references on active surfaces | PASS |
| Automated checks pass | PASS |
