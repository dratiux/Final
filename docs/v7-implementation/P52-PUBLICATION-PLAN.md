# P52 Publication Plan

**Nothing in this plan has been executed.** It is the exact procedure for the owner's authorization.

## 1. Pre-publication revalidation (must pass immediately before tagging)

```bash
cd /mnt/nubiria/Projects/Final/08_Code
git status --porcelain            # must be empty
git branch --show-current        # main
git rev-parse v6.2.1^{}           # 2d234ac… (unchanged baseline)
git tag -l v7.0.0                # must be empty
git ls-remote --tags origin v7.0.0  # must print nothing
python3 scripts/build-delivery-manifest.py --output /tmp/publish-manifest.json
python3 scripts/collect-release-evidence.py --manifest /tmp/publish-manifest.json --output /tmp/publish-evidence.json
python3 skills/final/scripts/release_evaluator.py \
  --manifest /tmp/publish-manifest.json --evidence /tmp/publish-evidence.json \
  --approvals docs/v7-implementation/release/approvals --root . \
  --commit 9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb
# expected: "decision": "APPROVED"
```

If any value differs (release subject `sha256:e69464e7…`), stop: the approvals no longer apply.

## 2. Tag

```bash
git tag -a v7.0.0 9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb -m "Final v7.0.0"
git cat-file -t v7.0.0                 # tag
git rev-parse v7.0.0^{}                # 9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb
```

Target: **`9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`**.

## 3. Push

```bash
git push origin main                  # branch (includes the internal evidence commits)
git push origin v7.0.0                 # the annotated tag
git ls-remote origin main v7.0.0       # verify both
```

Atomic push where supported: `git push --atomic origin main v7.0.0`.

## 4. GitHub Release

```bash
gh release create v7.0.0 --repo dratiux/Final \
  --title "Final v7.0.0" \
  --notes-file docs/releases/v7.0.0.md \
  --latest
```

Expected URL: `https://github.com/dratiux/Final/releases/tag/v7.0.0`.

## 5. Post-publication verification

```bash
gh release view v7.0.0 --repo dratiux/Final --json tagName,isDraft,isPrerelease,publishedAt,url
git ls-remote --tags origin v7.0.0
git rev-parse v6.2.1^{}   # must still be 2d234ac…
```

Then set the CHANGELOG date to the real publication date in a follow-up commit (never before publication).

## 6. Abort conditions

- Working tree not clean, branch not `main`.
- Release subject differs from `sha256:e69464e7…`.
- Any approval invalid or missing.
- Delivery decision not `APPROVED`.
- `v7.0.0` already exists locally or remotely.
- `v6.2.1` moved.
- Any push failure: stop; do not force-push.

## 7. Rollback

Per `docs/upgrading.md` § Rollback: before a remote tag exists a local tag can be removed after proving it is absent remotely; once pushed the tag is immutable and a corrective patch release is used.
