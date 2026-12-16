import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser(description='Read-only prepared split byte integrity check')
p.add_argument('training',type=Path);p.add_argument('testing',type=Path);a=p.parse_args()
refs=json.loads(Path(__file__).with_name('prepared_split_hashes.json').read_text())['files']
for name,path in [('training',a.training),('testing',a.testing)]:
    ref=refs[name]
    if not path.is_file() or path.stat().st_size!=ref['size']:raise SystemExit(f'{name}: size mismatch')
    with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=ref['sha256']:raise SystemExit(f'{name}: digest mismatch')
    print(f'{name}: reference size and SHA-256 match')
