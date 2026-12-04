"""Usage: python tools/validate_delivery.py delivery.json [root]. Checks IDs, paths and sha256; not visual/audio quality."""
import json,sys,hashlib,re
from pathlib import Path
root=Path(sys.argv[2] if len(sys.argv)>2 else '.').resolve()
d=json.loads(Path(sys.argv[1]).read_text()); contract=json.loads((root/'contracts/asset_requests.json').read_text()); requests={x['id']:x for x in contract['requests']}; errors=[]
task=requests.get(d.get('task_id'))
if not task: errors.append('Unknown task ID')
if d.get('contract_version')!=contract['contract_version']: errors.append('Contract mismatch')
for f in d.get('files',[]):
 p=(root/f['path']).resolve()
 if not p.is_relative_to(root): errors.append('Path escapes root'); continue
 if not p.is_file(): errors.append(f'Missing: {p}'); continue
 if hashlib.sha256(p.read_bytes()).hexdigest()!=f.get('sha256'): errors.append(f'Checksum mismatch: {p}')
 if not f.get('license'): errors.append(f'Missing license: {p}')
if task and task['path'] not in [f['path'] for f in d.get('files',[])]: errors.append('Canonical requested path absent')
if not d.get('validation'): errors.append('Validation evidence missing')
if errors: print('\n'.join(errors)); sys.exit(1)
print('Metadata/checksum validation passed. Runtime and creative acceptance remain pending.')
