#!/usr/bin/env python3
"""P77 pre-fix reproduction harness (read-only over the repository).

Captures the P76 findings against the pre-fix implementation:
  P76-01 forged proof accepted as trusted
  P76-02 fabricated owner approval + caller policy downgrades an observation
  P76-03 proof consumed without target binding
  P76-04 optional profile without evidence/justification
  P76-05 authenticated exception path unreachable
  P76-06 malformed finding crashes instead of fail-closed
  P76-07 relative out-dir breaks the scan

Writes only under the given output directory. Usage:
    python3 repro.py <output-dir>
"""
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path('/mnt/nubiria/Projects/Final/08_Code')
ROOT = Path('/usr/local/lib/final-trusted')
OUT = Path(sys.argv[1]).resolve()
WORK = OUT / 'work'
WORK.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import security_proof as sp  # noqa: E402
import approval_auth as aa  # noqa: E402

records = []


def run(rid, argv, env=None, cwd=None):
    argv = [str(a) for a in argv]
    full_env = dict(__import__('os').environ)
    full_env.update(env or {})
    proc = subprocess.run(argv, cwd=str(cwd) if cwd else None, env=full_env,
                          capture_output=True, text=True, timeout=300)
    rec = {'id': rid, 'command': argv, 'env': env or {}, 'cwd': str(cwd) if cwd else None,
           'exit_code': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr}
    records.append(rec)
    print(f"{rid}: exit={proc.returncode}")
    return rec


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


target = WORK / 'target'
target.mkdir(parents=True, exist_ok=True)
(target / 'config.py').write_text('AWS_ACCESS_KEY_ID = "AKIA' + 'Z' * 16 + '"\n')
empty = WORK / 'empty.json'
empty.write_text('{"findings": []}')
malformed = WORK / 'malformed.json'
malformed.write_text('[1]')

# Genuine trusted scan of the target (pre-fix installed component).
genuine_out = WORK / 'genuine-out'
run('genuine_scan', [sys.executable, ROOT / 'security_proof.py', 'scan',
                     '--target', target, '--out-dir', genuine_out])
genuine_proof = sorted(genuine_out.glob('*security.proof.json'))[-1]
genuine = json.loads(genuine_proof.read_text())
run('genuine_verdict', [sys.executable, ROOT / 'verdict.py', empty,
                        '--proposed', 'READY TO SHIP', '--profile', 'API',
                        '--target', target, '--security-out-dir', WORK / 'genuine-verdict'])

# ---- P76-01: fabricated proof with zero observations ----------------------
scanner = ROOT / 'final_security.py'
mod = sp._load_scanner_module(scanner)
digest, manifest = sp._current_tree_digest(target, mod)
run_id = 'forged-run'
report = {'target': str(target), 'run_id': run_id,
          'files_scanned': manifest['counts']['scanned'], 'observations': [],
          'limitations': [], 'manifest': manifest, 'manifest_digest': digest,
          'pattern_set_digest': manifest['pattern_set_digest']}
report_path = WORK / 'forged-report.json'
report_path.write_text(json.dumps(report, indent=2))
envelope = {'envelope': 'final.envelope/1.0', 'capability': 'finalsecurity',
            'run_id': run_id, 'mode': 'scan', 'outputs': [],
            'execution': {'status': 'completed'}, 'limitations': [], 'inputs': [],
            'outcome_ref': {'uri': str(report_path), 'sha256': sha(report_path),
                            'produced_by': {'capability': 'finalsecurity',
                                            'version': '0.1.0', 'run_id': run_id},
                            'ts': '2026-12-19T00:00:00Z'}}
env_path = WORK / 'forged-envelope.json'
env_path.write_text(json.dumps(envelope, indent=2))
forged = {'artifact': 'final.security-proof/1', 'version': '1',
          'proof_component_version': '1', 'run_id': run_id,
          'trust_class': 'protected', 'protected_root': str(ROOT),
          'target': {'root': str(target.resolve()), 'root_label': target.name,
                     'git': manifest['target']['git']},
          'envelope': {'path': str(env_path), 'sha256': sha(env_path)},
          'report': {'path': str(report_path), 'sha256': sha(report_path)},
          'manifest_digest': digest,
          'pattern_set_digest': manifest['pattern_set_digest'],
          'scanner': {'path': str(scanner), 'sha256': sha(scanner), 'version': '0.1.0'},
          'proof_component_sha256': sha(ROOT / 'security_proof.py'),
          'counts': manifest['counts'], 'reconciled': True,
          'started_at': '2026-12-19T00:00:00Z',
          'generated_at': '2026-12-19T00:00:00Z'}
forged_path = WORK / 'forged.proof.json'
forged_path.write_text(json.dumps(forged, indent=2))
run('p76_01_forged_verify', [sys.executable, ROOT / 'security_proof.py', 'verify',
                             '--proof', forged_path, '--target', target,
                             '--require-trusted'])
run('p76_01_forged_verdict', [sys.executable, ROOT / 'verdict.py', empty,
                              '--proposed', 'READY TO SHIP', '--profile', 'API',
                              '--target', target, '--security-proof', forged_path])

# ---- P76-02: fabricated approval + caller policy --------------------------
report_genuine = json.loads(Path(genuine['report']['path']).read_text())
obs = report_genuine['observations'][0]
candidate = aa.candidate_digest([], genuine['manifest_digest'], 'API')
scope = f"scanner:{obs['pattern']}:{obs['path']}:{obs['line']}"
reason = 'accepted risk'
repo_identity = aa.repository_identity(target)
binding = aa.exception_binding(repository=repo_identity, scope=scope, reason=reason,
                              policy_version='final.governance/1', candidate=candidate)
subject = aa.exception_subject(binding)
now = datetime.datetime.now(datetime.timezone.utc)
stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
expires = (now + datetime.timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
policy = WORK / 'attacker-policy.json'
policy.write_text(json.dumps({'policy': 'final.owner-policy/1',
                              'authorized_owner': {'local_user': 'attacker'}}))


def approval(scope, reason, candidate, aid, repo=None):
    b = aa.exception_binding(repository=repo or repo_identity, scope=scope, reason=reason,
                            policy_version='final.governance/1', candidate=candidate)
    s = aa.exception_subject(b)
    return {'artifact': 'final.approval/1', 'schema_version': 1,
            'approval_id': aid, 'action_class': 'A5',
            'stage': 'final.verification', 'scope': f'Security exception: {scope}',
            'subject': s, 'subject_digest': aa.subject_digest(s),
            'security_exception': b, 'policy_version': 'final.governance/1',
            'project_id': 'prj_final_repository_release', 'decision': 'granted',
            'status': 'active',
            'approver': {'identity': 'owner', 'role': 'project-owner'},
            'authentication': {'mechanism': 'local-interactive-tty',
                               'os_user': 'attacker', 'authenticated_at': stamp},
            'requested_by': 'run:reviewer', 'producer_identity': 'run:reviewer',
            'granted_at': stamp, 'expires_at': expires, 'conditions': [],
            'evidence_refs': [], 'invalidated': None, 'used_for': []}


disp_approval = approval(scope, reason, candidate, 'APR-P77-DISPOSITION')
disp = WORK / 'disposition.json'
disp.write_text(json.dumps({'dispositions': [{
    'pattern': obs['pattern'], 'path': obs['path'], 'line': obs['line'],
    'line_sha256': obs['line_sha256'], 'disposition': 'accepted-risk',
    'reason': reason, 'approval': disp_approval}]}, indent=2))
run('p76_02_fabricated_disposition', [sys.executable, ROOT / 'verdict.py', empty,
                                     '--proposed', 'READY TO SHIP', '--profile', 'API',
                                     '--target', target,
                                     '--scan-disposition', disp],
    env={'FINAL_OWNER_POLICY': str(policy)})

# ---- P76-03: genuine proof from another repository, no --target ----------
clean = WORK / 'clean'
clean.mkdir(exist_ok=True)
(clean / 'a.py').write_text('x = 1\n')
clean_out = WORK / 'clean-out'
run('p76_03_clean_scan', [sys.executable, ROOT / 'security_proof.py', 'scan',
                          '--target', clean, '--out-dir', clean_out])
clean_proof = sorted(clean_out.glob('*security.proof.json'))[-1]
run('p76_03_cross_repo_no_target', [sys.executable, ROOT / 'verdict.py', empty,
                                    '--proposed', 'READY TO SHIP', '--profile', 'API',
                                    '--security-proof', clean_proof])

# ---- P76-04: inconclusive detection + Optional-Security profile ----------
sys.path.insert(0, str(REPO / 'skills/final/scripts/engines'))
import importlib
pr = importlib.import_module('profile_resolution')
inconclusive = WORK / 'inconclusive'
inconclusive.mkdir(exist_ok=True)
det = pr.detect_repository_profile(inconclusive)
resolved = pr.resolve_profile_with_evidence(cli='Library', target=inconclusive)
records.append({'id': 'p76_04_inconclusive_profile', 'command': 'resolve_profile_with_evidence(cli=Library, target=<empty repo>)',
                'exit_code': 0, 'stdout': json.dumps({'detection': det, 'resolved': resolved}, indent=2),
                'stderr': '', 'env': {}, 'cwd': None})
print('p76_04_inconclusive_profile: exit=0')

# ---- P76-05: authenticated exception is ineffective in the CLI ------------
clean_proof_doc = json.loads(clean_proof.read_text())
exc_candidate = aa.candidate_digest([], clean_proof_doc['manifest_digest'], 'Library')
exc_approval = approval('repository', 'review exception', exc_candidate,
                        'APR-P77-EXCEPTION', repo=aa.repository_identity(clean))
exc_path = WORK / 'exception-approval.json'
exc_path.write_text(json.dumps(exc_approval))
run('p76_05_exception_cli', [sys.executable, ROOT / 'verdict.py', empty,
                             '--proposed', 'READY TO SHIP', '--profile', 'Library',
                             '--target', clean,
                             '--security-exception-approval', exc_path,
                             '--security-exception', 'review exception'],
    env={'FINAL_OWNER_POLICY': str(policy)})

# ---- P76-06: malformed finding -------------------------------------------
run('p76_06_malformed_finding', [sys.executable,
                                 REPO / 'skills/final/scripts/engines/verdict.py',
                                 malformed])

# ---- P76-07: relative --security-out-dir ---------------------------------
run('p76_07_relative_out_dir', [sys.executable,
                                REPO / 'skills/final/scripts/engines/verdict.py',
                                empty, '--proposed', 'READY TO SHIP', '--profile', 'API',
                                '--target', target, '--security-out-dir', 'relative-out'],
    cwd=WORK)

(OUT / 'pre-fix-reproductions.json').write_text(json.dumps({
    'captured_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    'repo_head': subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'],
                                capture_output=True, text=True).stdout.strip(),
    'records': records}, indent=2))
print('wrote', OUT / 'pre-fix-reproductions.json')
