from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parents[1]
items=json.loads((root/'SHA256_MANIFEST.json').read_text(encoding='utf-8'))
errors=[]
for item in items:
    p=root/item['path']
    if not p.exists(): errors.append('MISSING '+item['path']);continue
    if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:errors.append('CHANGED '+item['path'])
if errors:
    print('\n'.join(errors));sys.exit(1)
print('Verified',len(items),'files against the version 1.0.0 SHA-256 manifest.')
