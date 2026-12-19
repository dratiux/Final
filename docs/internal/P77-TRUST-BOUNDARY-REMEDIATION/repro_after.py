#!/usr/bin/env python3
"""P77 post-remediation reproduction harness (repository code, read-only).

The protected installation still contains the pre-fix code because a
privileged upgrade is not available in this session; installed-path results
are therefore pre-fix evidence only. This harness runs the same P76 cases
against the remediated repository code where that is possible.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path('/mnt/nubiria/Projects/Final/08_Code')
OUT = Path(sys.argv[1]).resolve()
WORK = Path('/tmp/opencode/p77/evidence-prefix/work')
OUT.mkdir(parents=True, exist_ok=True)
VERDICT = REPO / 'skills/final/scripts/engines/verdict.py'
records = []


def run(rid, argv, env=None, cwd=None):
    argv = [str(a) for a in argv]
    full = dict(__import__('os').environ)
    full.update(env or {})
    p = subprocess.run(argv, cwd=str(cwd) if cwd else None, env=full,
                       capture_output=True, text=True, timeout=300)
    records.append({'id': rid, 'command': argv, 'env': env or {},
                    'exit_code': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr})
    print(f"{rid}: exit={p.returncode}")
    return p


target = WORK / 'target'
empty = WORK / 'empty.json'
forged = WORK / 'forged.proof.json'
clean_proof = sorted((WORK / 'clean-out').glob('*security.proof.json'))[-1]
disp = WORK / 'disposition.json'
policy = WORK / 'attacker-policy.json'
exc = WORK / 'exception-approval.json'

run('p77_01_forged_proof_repo_verdict', [sys.executable, VERDICT, empty,
                                         '--proposed', 'READY TO SHIP', '--profile', 'API',
                                         '--target', target, '--security-proof', forged])
run('p77_02_fabricated_disposition_repo_verdict', [sys.executable, VERDICT, empty,
                                                   '--proposed', 'READY TO SHIP', '--profile', 'API',
                                                   '--target', target, '--scan-disposition', disp],
    env={'FINAL_OWNER_POLICY': str(policy)})
run('p77_03_proof_without_target', [sys.executable, VERDICT, empty, '--proposed',
                                    'READY TO SHIP', '--profile', 'API',
                                    '--security-proof', clean_proof])
run('p77_05_exception_approval', [sys.executable, VERDICT, empty, '--proposed',
                                  'READY TO SHIP', '--profile', 'Library',
                                  '--target', target,
                                  '--security-exception-approval', exc,
                                  '--security-exception', 'review exception'],
    env={'FINAL_OWNER_POLICY': str(policy)})
run('p77_06_malformed_finding', [sys.executable, VERDICT, WORK / 'malformed.json'])
run('p77_07_relative_out_dir', [sys.executable, VERDICT, empty, '--proposed',
                                'READY TO SHIP', '--profile', 'API', '--target', target,
                                '--security-out-dir', 'relative-out'], cwd=WORK)
sys.path.insert(0, str(REPO / 'skills/final/scripts/engines'))
import profile_resolution as pr
try:
    pr.resolve_profile_with_evidence(cli='Library', target=WORK / 'inconclusive')
    prof = {'exit_code': 1, 'stdout': 'ACCEPTED (defect)', 'stderr': ''}
except pr.ProfileResolutionError as exc:
    prof = {'exit_code': 0, 'stdout': f'REFUSED: {exc}', 'stderr': ''}
records.append({'id': 'p77_04_inconclusive_profile', 'command':
                'resolve_profile_with_evidence(cli=Library, target=<empty repo>)',
                'env': {}, **prof})
print('p77_04_inconclusive_profile:', prof['stdout'][:80])

(OUT / 'after-reproductions.json').write_text(json.dumps(
    {'repo_head': subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'],
                                 capture_output=True, text=True).stdout.strip(),
     'note': ('Installed-path Trusted-PASS remediation is covered by the P77 unit '
              'regression (proof_authenticated) because the protected installation '
              'cannot be upgraded without an administrator.'),
     'records': records}, indent=2))
print('wrote', OUT / 'after-reproductions.json')
