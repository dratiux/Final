---
name: final-delivery
description: "Delivery stage of Final (stage 8 of 8). Prepares the completed work for handoff: inventories exactly what is being delivered and with which content hashes, confirms version alignment, documents a rollback path, runs the delivery checklist, and states the work's limitations. Invoked by /final or independently by /final-delivery."
---

# Delivery — what the finished work contains, and how to take it back
Version: 0.5.1

Delivery is the eighth and final stage of Final. It does **not** deploy,
and it does not claim the work is safe because it was checked. It does
something smaller and more useful: it makes the finished work
*handoff-able* — it inventories exactly what is included (with content
hashes so nothing can be silently substituted), confirms the version is
aligned everywhere it appears, documents a concrete rollback path, runs a
delivery checklist, and attaches the known limitations so the owner receives
the work with its eyes open.

Its output is a **delivery manifest** — one file, Markdown by default, plus a
machine-readable JSON sidecar when the deterministic check is run.

## What you are producing

A **delivery manifest** containing:

1. **Release identity.** Which product, which version, which tag. These must
   agree across every place the version appears (the manifest, `version.json`,
   the skill version fields, any changelog) — a version string that differs
   between two files is a broken delivery.
2. **The artifacts being delivered** — every file or piece of work included,
   each with its path, its kind (skill, doc, plugin, host, script, spec), and
   its content hash (sha256). A list with paths and no hashes is a wish list,
   not a manifest.
3. **Version sync** — the set of places the version string appears, each
   confirmed to match the release version.
4. **Rollback** — how to take it back: the previous manifest (or prior known
   good state) and the concrete procedure to get there. "Undo the deployment"
   is not a rollback; a named previous state and the steps to restore it is.
5. **The delivery checklist** — six checks, each pass or fail:
   - `DL-C1` Release identity is consistent (product, version, tag agree);
   - `DL-C2` Every listed artifact is present and its hash matches what is
     actually on disk (when hashes are verified);
   - `DL-C3` All required version carriers are aligned;
   - `DL-C4` A rollback path exists and its previous state is named;
   - `DL-C5` The work's limitations are documented and attached to the
     manifest;
   - `DL-C6` No open blockers remain from the verification stage.
6. **Blockers** — must be empty. Any open blocker from Verification stops
   delivery.
7. **Limitations** — carried forward from Verification: what this delivery
   honestly does not cover.

## How to run the stage

1. **Read the verification report, the development record, and the change
   manifest.** Delivery is the packaging of what was built and verified —
   not a fresh assessment. If Verification came back NOT READY, delivery does
   not proceed; it reports the blockers and stops.
2. **Assemble the release identity.** Decide the version and tag
   (this is the owner's call if it matters, and the agent's call to align).
3. **List the artifacts** with paths and kinds, then hash each — use the
   `artifact_identity` helper for confined, bounded hashing, or `sha256sum`
   directly.
4. **Check version sync.** Find every place the version string appears and
   confirm they all match. Fix drift or report it.
5. **Write the rollback.** Name the previous state and the procedure.
6. **Run the checklist.** Each of the six items pass or fail, honestly.
   A check you did not perform is fail, not pass.
7. **Attach the limitations.** Carry the Verification limitations forward
   verbatim so the owner is not surprised.
8. **Present to the owner.** The finished work, what it contains, what it
   does *not* cover, and the rollback. The owner decides whether to ship it;
   this stage does not decide that.

If the environment has Python 3, a deterministic helper validates the
manifest's shape: release identity, artifact paths and hashes (with optional
confined on-disk hash verification under `--root`), version sync, a rollback
with a named previous state, the six-checklist all present, and no open
blockers. It never authenticates anything and never deploys — `--execute`
always refuses.

```
python3 "${CLAUDE_SKILL_DIR}/scripts/delivery_stage.py" --validate manifest.json [--root .]
python3 "${CLAUDE_SKILL_DIR}/scripts/delivery_stage.py" --self-test
```

`--execute` is present to make refusal explicit: Deployment is not something
Final does, and will never do, without the owner.

## Boundaries

- Delivery does not deploy. Not to a server, not to a package registry, not
  to a store. Preparing the manifest is the last thing Final does; shipping
  is the owner's.
- It does not re-run Verification. It packages what Verification already
  found, with the same limitations attached.
- It is honest about what it cannot hash or confirm. A missing artifact is
  reported as missing.

## Result

- The **delivery manifest** (Markdown + optional JSON sidecar), stable name,
  e.g. `delivery.md`.
- A report to the owner: what is delivered, the version, the rollback path,
  the checklist results, and the attached limitations.
- This is the end of the eight stages. The owner now has the finished work,
  knows exactly what it contains, and knows how to take it back.
