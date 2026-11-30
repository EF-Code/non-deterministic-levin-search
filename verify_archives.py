"""Read-only verification of the publication review's pinned study snapshots.

Requires Git history containing the commits in audit/publication-manifest.json.
Does not run experiments, verify mathematical proofs, or compare wall timings.
"""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def git_blob(commit, name):
    return subprocess.check_output(['git', 'show', f'{commit}:{name}'], cwd=ROOT)


def main():
    manifest = json.loads((ROOT/'audit/publication-manifest.json').read_text())
    checked = 0
    for study in manifest['studies']:
        commit = study['snapshot_commit']
        record = study['record']
        payload = (ROOT/record).read_bytes()
        if digest(payload) != study['record_sha256'] or git_blob(commit,record) != payload:
            raise RuntimeError(f'Recorded artifact changed: {record}')
        data = json.loads(payload)
        declared = data['source_sha256']
        if isinstance(declared,str):
            declared = {'experiment.py':declared}
        if declared != study['recorded_sources']:
            raise RuntimeError(f'Source declarations changed: {record}')
        for name, expected in declared.items():
            if digest(git_blob(commit,name)) != expected:
                raise RuntimeError(f'Snapshot source mismatch: {commit}:{name}')
            checked += 1
        for value, expected in data.get('input_sha256',{}).items():
            if digest(value.encode()) != expected:
                raise RuntimeError(f'Input hash mismatch: {record}')
        for run in data.get('runs',[]):
            if 'input_sha256' in run and digest(run['input'].encode()) != run['input_sha256']:
                raise RuntimeError(f'Run input hash mismatch: {record}')
        if 'instances_sha256' in data:
            name = 'outputs/instances.json'
            if digest((ROOT/name).read_bytes()) != data['instances_sha256']:
                raise RuntimeError('Pilot input hash mismatch')
            if digest(git_blob(commit,name)) != data['instances_sha256']:
                raise RuntimeError('Pilot snapshot input hash mismatch')
        print(f"{study['study']}: pinned artifact and {len(declared)} recorded sources verified")
    print(f'OK: {len(manifest["studies"])} archives and {checked} recorded source hashes. No experiment rerun.')


if __name__ == '__main__':
    main()
