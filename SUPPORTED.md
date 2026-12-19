# Supported environments

Final is language- and framework-agnostic: it orchestrates a lifecycle and
invokes deterministic, standard-library tooling. It does not depend on a
particular project framework.

## Toolchain

| Requirement | Minimum | Needed for |
|---|---|---|
| Python | 3.9 | All deterministic scripts (standard library only) |
| Node.js | 18 | Skills CLI and the optional OpenCode plugin |
| npm | 9 | Installing through the skills CLI |

## Hosts

Host support and its verified limits are documented in
[docs/hosts.md](docs/hosts.md). Only hosts with recorded evidence are claimed;
structural tests are not a live-host guarantee.

## Platforms

The scripts are portable Python. Protected installation of the trusted
verification stack is Linux-only in this release; macOS and Windows protected
installs are design-only and are not claimed.

## Framework profiles

The audit engine contains framework-oriented heuristics and knowledge. They
inform analysis; they are not a compatibility guarantee for any framework and
do not certify a project. No framework is listed as "fully supported" merely
because a profile exists.

## What is not promised

- Universal host compatibility.
- Framework-specific certification.
- Deployment execution.
