# Upgrading from an earlier release

Final v7 is a major release. The skill layout and command surface changed.

## Recommended path

1. Remove the previously installed Final skills from your agent's skills
   directory (or use your skills CLI's removal command).
2. Install the current release:

   ```bash
   npx skills add dratiux/Final
   ```

3. Restart your agent.
4. Use `/final` as the single entry point. The eight stage commands are
   `/final-discovery` … `/final-delivery`.

## Commands

The previous single internal companion command is retired. If your host still
shows it, it comes from an old installed copy; remove that copy.

## Outputs and state

- Artifacts written by earlier releases remain valid hash-pinned records. They
  are not rewritten.
- Runtime defaults moved to the `final` namespace. Existing content under the
  earlier namespace is **not** moved automatically. Set `FINAL_OUTPUT_DIR` if
  you want to keep using an existing location, or migrate the files yourself.
- Project State is a new artifact. An earlier workflow state and discovery
  artifact can be migrated (dry-run first):

  ```bash
  python3 skills/final/scripts/project_state.py --state-dir DIR migrate \
    --workflow old-workflow-state.json --discovery old-discovery-spec.json
  ```

## Rollback

### Before a release tag exists

No release tag exists yet. Correct a defect with ordinary commits:
revert the offending commit(s), re-run the checks, and continue. The
published baseline (`v6.2.1`) is never touched.

### Local tag exists but has not been pushed

A local-only tag can be removed as a controlled correction:

```bash
git tag -l v7.0.0                      # confirm it exists locally
git ls-remote --tags origin v7.0.0      # must print nothing (not on the remote)
git tag -d v7.0.0                      # remove the local tag only
# fix, validate, then re-tag
```

Never delete, move or recreate a tag that exists on the remote. If
`git ls-remote` prints the tag, treat it as published (next section).

### Tag has been pushed

Treat the tag as immutable. Do not delete, move or recreate it. Correct
defects with a new patch release that documents the affected versions.

### GitHub Release has been published

Preserve the published tag and release history. Publish a corrective release.
Document affected versions and migration implications in that release.

### Runtime and Project State recovery

- Keep the pre-migration state backup; migration is one-way.
- A corrupt state head is quarantined, never reset. Restore with:

  ```bash
  python3 skills/final/scripts/project_state.py --state-dir DIR validate --chain
  python3 skills/final/scripts/project_state.py --state-dir DIR recover --restore
  ```

- Recovery writes a new revision with a recorded note. It never fabricates
  approval records or evidence.

### Trusted installation recovery

Use the installer's recorded rollback metadata:

```bash
sudo python3 scripts/install-trusted.py rollback
sudo python3 scripts/install-trusted.py verify
```

Verify the resulting trust class and digests, and preserve the audit output.
Never run a production rollback merely to demonstrate that the command exists.

### Installed skills

Restoring the previous skills tree restores the previous behavior. Artifacts
already written remain valid hash-pinned records.
