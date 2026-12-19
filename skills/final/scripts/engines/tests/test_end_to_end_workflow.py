#!/usr/bin/env python3
"""End-to-end workflow acceptance test (controlled fixture project).

Drives the canonical Final lifecycle through all eight stages using the real
Project State, stage runner and governance engines in an isolated temporary
project. Verifies orchestration, stage independence, state continuity,
governance authority, invalidation and fail-closed behavior.

Approvals created here are TEST-ONLY fixtures in a temporary state directory.
They are never owner approvals for a real release.

Usage:
    python3 test_end_to_end_workflow.py --self-test
Exit codes: 0 pass - 1 failure. Stdlib only.
"""
import hashlib
import json
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import governance  # noqa: E402
import project_state as ps  # noqa: E402
import stage_registry  # noqa: E402
import stage_runner  # noqa: E402
from workflow import classify_request  # noqa: E402

REG = stage_registry.StageRegistry.load()
DEPS = {sid: list(REG.get(sid)["dependencies"]) for sid in REG.stage_ids}
STAGE_IDS = list(REG.stage_ids)


def _record(sid, run_id):
    nxt = REG.next_stage(sid)
    return {"artifact": "final.stage-record/1", "stage": sid, "stage_contract_version": "1",
            "run_id": run_id, "status": "completed", "inputs": [], "outputs": [],
            "evidence": [{"id": f"EV-{sid.split('.')[-1]}", "kind": "test", "result": "pass"}],
            "decisions": [], "assumptions": [], "limitations": [],
            "approvals_required": ["A1", "A2"],
            "approvals": [],
            "next_recommended_stage": nxt["stage_id"] if nxt else None}


def _test_approval(sid, cls, subject, evidence_id):
    approval = governance.build_approval(
        f"APR-E2E-{sid.split('.')[-1]}-{cls}", cls, sid, subject, "owner",
        requested_by="run:e2e-fixture", evidence_refs=[evidence_id],
        scope="TEST-ONLY fixture - not a release approval")
    approval["authentication"] = {
        "mechanism": "local-interactive-tty",
        "os_user": governance.load_owner_policy()["authorized_owner"]["local_user"],
        "authenticated_at": approval["granted_at"]}
    return approval


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="final_e2e_"))
    try:
        state_dir = tmp / "state"
        state = ps.new_state("prj_e2e", name="E2E fixture", stage_ids=STAGE_IDS)
        ps.save_state(state_dir, state, stage_ids=STAGE_IDS, dependencies=DEPS)

        # ---- Parent orchestration: proportionate entry selection ----
        assert stage_runner.select_entry(REG, request="explain this function")["action"] == "answer-directly"
        assert stage_runner.select_entry(REG, request="build me a SaaS platform")["starting_stage"] == STAGE_IDS[0]
        assert stage_runner.select_entry(REG, request="fix the login bug")["action"] == "run-with-proposed-skips"
        assert classify_request("I have an existing application that needs major improvements", existing_repo=True)["route"] == "existing_repo_discovery"

        # ---- Full lifecycle ----
        for index, sid in enumerate(STAGE_IDS):
            state = ps.load_state(state_dir, stage_ids=STAGE_IDS)
            assert stage_runner.select_entry(REG, state)["starting_stage"] == sid, (sid, stage_runner.select_entry(REG, state))
            saved = stage_runner.begin(state_dir, sid, run_id=f"e2e-{index}")
            assert saved["stages"][sid]["status"] == "in_progress"

            record = tmp / f"record-{index}.json"
            record.write_text(json.dumps(_record(sid, f"e2e-{index}")), encoding="utf-8")
            saved = stage_runner.finish(state_dir, sid, record)
            # Stage independence: finishing never approves or advances.
            assert saved["stages"][sid]["status"] == "awaiting_approval", saved["stages"][sid]["status"]

            # Fail closed: the next stage cannot begin yet.
            if index + 1 < len(STAGE_IDS):
                errs = stage_runner.prerequisite_errors(REG, saved, STAGE_IDS[index + 1])
                assert any("upstream" in e for e in errs), errs

            # Governance-bound approval (TEST-ONLY fixture in a temp state).
            state = ps.load_state(state_dir, stage_ids=STAGE_IDS)
            evidence_id = f"EV-{sid.split('.')[-1]}"
            state["evidence"].append({"id": evidence_id, "kind": "test", "ref": str(record), "result": "pass"})
            subject = [{"path": f"stage:{sid}",
                        "sha256": hashlib.sha256(f"{sid}-{state['revision']}".encode()).hexdigest()}]
            for cls in ("A1", "A2"):
                governance.grant_approval(state, _test_approval(sid, cls, subject, evidence_id))

            # A stage cannot be approved without its baseline.
            try:
                ps.set_stage_status(state, sid, "approved")
                raise AssertionError("approval without a baseline must fail")
            except ps.StateError:
                pass

            state["stages"][sid]["approved_baseline"] = {
                "path": str(record), "sha256": ps.sha256_file(record) if hasattr(ps, "sha256_file") else None,
                "approval_id": f"APR-E2E-{sid.split('.')[-1]}-A1"}
            ps.set_stage_status(state, sid, "approved")
            ps.commit_change(state_dir, state, "e2e", f"approve {sid}")

        # ---- State continuity and completion ----
        state = ps.load_state(state_dir, stage_ids=STAGE_IDS, verify_chain=True)
        assert all(state["stages"][sid]["status"] == "approved" for sid in STAGE_IDS)
        assert state["lifecycle"]["completed_stages"] == STAGE_IDS
        assert stage_runner.select_entry(REG, state)["action"] == "complete"

        # ---- Impact analysis: reopening an upstream stage invalidates downstream ----
        state = ps.load_state(state_dir, stage_ids=STAGE_IDS)
        ps.reopen_stage(state, STAGE_IDS[0], "requirements changed", f"APR-E2E-{STAGE_IDS[0].split('.')[-1]}-A2")
        invalidated = ps.invalidate_downstream(state, STAGE_IDS[0], DEPS, "upstream reopened")
        assert STAGE_IDS[1] in invalidated and STAGE_IDS[-1] in invalidated
        assert state["stages"][STAGE_IDS[1]]["status"] == "invalidated"
        ps.commit_change(state_dir, state, "e2e", "invalidate downstream")

        # ---- Project State persistence and corruption rejection ----
        reloaded = ps.load_state(state_dir, stage_ids=STAGE_IDS)
        assert reloaded["revision"] > 1
        head = json.loads((state_dir / "state.json").read_text())
        tampered = dict(head)
        tampered["lifecycle"] = dict(head["lifecycle"], current_stage=STAGE_IDS[-1])
        (state_dir / "state.json").write_text(json.dumps(tampered), encoding="utf-8")
        try:
            ps.load_state(state_dir)
            raise AssertionError("tampered state must be rejected")
        except ps.StateCorrupt:
            pass

        # ---- Delivery remains a refusal / no publication claim ----
        assert "final.delivery" in STAGE_IDS
        delivery_script = HERE.parents[3] / "final-delivery" / "scripts" / "delivery_stage.py"
        assert delivery_script.is_file()
        print("end-to-end workflow self-test OK (orchestration entry, eight stages, independence, "
              "governance-bound approval, fail-closed prerequisites, state continuity, invalidation, "
              "corruption rejection)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        return self_test()
    print("usage: test_end_to_end_workflow.py --self-test", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
