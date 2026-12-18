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

Restoring the previous release's skills tree restores the previous behavior.
Artifacts already written remain valid. Project State is one-way: keep a backup
of the state directory before migrating.
