# Installation

## Requirements

| Requirement | Minimum | Needed for |
|---|---|---|
| Python | 3.9 | All deterministic scripts (standard library only) |
| Node.js | 18 | Skills CLI and the optional OpenCode plugin |
| npm | 9 | Installing through the Skills CLI |

Any Skills-compatible host can load the Skills.

## Install with the skills CLI

```bash
npx skills add dratiux/Final          # project scope
npx skills add dratiux/Final -g       # global
npx skills add dratiux/Final --list   # list without installing
```

Then restart your agent and run `/final`.

The repository checkout is used automatically when one is present; the
stage helper scripts are plain Python 3 and run from the checkout.

## Manual installation

Copy the skill directories (`skills/<skill-id>/`) into a Skills directory
your agent scans, keeping the `<skill-id>/SKILL.md` layout.

## Multi-host installer

```bash
python3 scripts/install-hosts.py --host opencode
```

Dry-run is the default: without `--apply`, the plan is printed and nothing
is written. Add `--apply` to write, and `--uninstall` / `--verify` to
remove or check an installation. See [hosts.md](hosts.md).

## Standalone CLI tools (`pipx` / `uvx`)

If you only want the deterministic Python CLI tools (zero runtime
dependencies, Python 3.9+ stdlib only) without installing the agent skills:

```bash
pipx install "git+https://github.com/dratiux/Final.git"
# or run one-off without installing:
uvx --from "git+https://github.com/dratiux/Final.git" final-review-cli --self-test
```

Console scripts exposed by `pyproject.toml`:

- `final-review-cli` (`code_review:main`)
- `final-semantic-map` (`semantic_map:main`)
- `final-import-sarif` (`import_sarif:main`)
- `final-state` (`workflow_state:main`)

## OpenCode repository-local

Repo-local registration files are `.opencode/agent/final.md` and
`.opencode/commands/*.md`. They can also be installed through the
multi-host installer.

## Git authentication (one-time, optional)

Required only if a stage touches authenticated git remotes (private
repositories, pushes). Reuse a CLI that is already logged in instead of
creating new credentials:

```bash
gh auth login      # one-time, only if gh is not logged in yet
gh auth setup-git  # point Git at gh's git-credential helper
gh auth status     # check status and account at any time
```

- `gh auth setup-git` is idempotent and only sets a per-host credential
  helper for the configured remotes; it does not touch other helper
  configuration.
- The token stays in the operating system keyring; `gh auth setup-git`
  creates no plaintext credential file or token in Git configuration.
- If an operation later fails on authentication, `gh auth status` says
  which side of the gap it is: not logged in (offer the one-time
  re-login) or logged in but lacking push/admin permission on the
  repository (report it; that is a repository-permission issue, not a
  credential issue).
- Credentials do expire. Final does not refresh or store them; it checks
  status, offers the host's re-authentication once, and reports the rest.
- Never paste a token into a stage document, commit, shell history, or
  the agent conversation. Final never asks for a secret.
