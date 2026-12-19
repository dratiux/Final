#!/usr/bin/env bash
# Owner-only approval sequence for Final v7.0.2 (P71).
#
# Run at an interactive terminal from anywhere inside this repository:
#     bash docs/v7-implementation/release/request-v7.0.2-approvals.sh
#
# It:
#   1. checks out the frozen release candidate in a temporary worktree,
#   2. regenerates the authoritative release evidence there,
#   3. runs the four owner approval commands (each asks YOU to confirm),
#   4. validates the resulting decision with the canonical evaluator.
#
# It never writes approvals itself: only you, at the terminal, can confirm.
# The candidate is frozen; this script does not modify it.
set -euo pipefail

REPO_ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
cd "$REPO_ROOT"

VERSION="7.0.2"
CANDIDATE="a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75"
SUBJECT="sha256:4f36c12640aa8528a5de1cbf8aac1c94ff956bfef9895ce4024580574bbad07f"
MANIFEST="docs/v7-implementation/P69-RELEASE-CANDIDATE-AND-END-TO-END-ACCEPTANCE/P69-CANDIDATE-MANIFEST.json"
WORKTREE="${TMPDIR:-/tmp}/final-v702-approval"
EVIDENCE="docs/v7-implementation/release/v7.0.2-evidence.json"
APPROVALS="docs/v7-implementation/release/approvals-v7.0.2"

echo "Final v${VERSION} owner approval"
echo "Candidate: ${CANDIDATE}"
echo "Subject:   ${SUBJECT}"
echo

if ! git cat-file -e "${CANDIDATE}^{commit}" 2>/dev/null; then
  echo "Candidate commit not found. Fetch the repository first." >&2
  exit 1
fi
if git ls-remote --tags origin "refs/tags/v${VERSION}" | grep -q .; then
  echo "Tag v${VERSION} already exists remotely; nothing to approve." >&2
  exit 1
fi

if [ ! -f "$EVIDENCE" ]; then
  echo "Regenerating release evidence at the frozen candidate in a temporary worktree..."
  rm -rf "$WORKTREE"
  git worktree add --detach "$WORKTREE" "$CANDIDATE" >/dev/null
  trap 'git worktree remove "$WORKTREE" --force >/dev/null 2>&1 || true' EXIT
  (
    cd "$WORKTREE"
    python3 scripts/build-delivery-manifest.py --output "${TMPDIR:-/tmp}/final-v702-manifest.json" >/dev/null
    python3 scripts/collect-release-evidence.py \
      --manifest "${TMPDIR:-/tmp}/final-v702-manifest.json" \
      --output "$REPO_ROOT/$EVIDENCE" >/dev/null
  )
fi

COMMON=(--version "$VERSION"
  --release-commit "$CANDIDATE"
  --release-subject "$SUBJECT"
  --evidence-digest "sha256:4246ecec1c078fd7e73ba281bb147cb383527a879e2b32ab6378d76fa19ae584"
  --controls-digest "sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5"
  --checklist-digest "sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43"
  --out-dir "$APPROVALS")

python3 skills/final/scripts/owner_approval.py "${COMMON[@]}" --class A1 --stage final.verification --approval-id APR-V702-A1-VERIFICATION
python3 skills/final/scripts/owner_approval.py "${COMMON[@]}" --class A1 --stage final.delivery     --approval-id APR-V702-A1-DELIVERY
python3 skills/final/scripts/owner_approval.py "${COMMON[@]}" --class A2 --stage final.delivery     --approval-id APR-V702-A2-DELIVERY
python3 skills/final/scripts/owner_approval.py "${COMMON[@]}" --class A7 --stage final.delivery     --approval-id APR-V702-A7-DELIVERY

echo
echo "Validating the release decision..."
python3 skills/final/scripts/release_evaluator.py \
  --manifest "$MANIFEST" --evidence "$EVIDENCE" --approvals "$APPROVALS" \
  --root . --commit "$CANDIDATE"

echo
echo "If the decision above is APPROVED with gate passed, the next step is the"
echo "protected publication workflow (release environment approval follows)."
