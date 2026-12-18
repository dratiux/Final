# P49 Report — Remaining Environment and Host Validation

**Status: COMPLETE to the limit of this environment.**

## 1. TCB

- Live protected installation verified (Class 1, digests, interpreter, ownership, metadata).
- Privileged reinstall/rollback: `IMPLEMENTATION_VALIDATED_LIVE_PENDING`; administrator procedure documented.
- Publication applicability: not a contractual condition while the live installation matches current sources (P46 determination).

## 2. Hosts

- OpenCode: agent discovery **LIVE VALIDATED**; commands **STRUCTURALLY VALIDATED**; plugin **UNIT TESTED**.
- Claude Code, Cursor, Codex CLI, Gemini CLI: **STRUCTURALLY VALIDATED / UNIT TESTED** only; no live sessions.
- The experimental HTTP API was probed and produced an empty command/agent set inconsistent with `debug agents`; it is recorded as inconclusive and not used as evidence.
- Public host documentation matches the evidence.

## 3. Outputs

- `P49-TCB-VALIDATION.md`
- `P49-HOST-COMPATIBILITY-MATRIX.md`
- this report

## 4. Remaining actions

Administrator: optional privileged TCB reinstall/verify. Owner environment: optional live host sessions where runtimes exist. Neither blocks publication on current evidence.
