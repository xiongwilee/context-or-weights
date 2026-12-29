"""Download one pinned Hugging Face snapshot and verify every file. Safe to rerun."""
import concurrent.futures as cf, hashlib, json, pathlib, subprocess, sys
repo, rev = sys.argv[1:3]
dst = pathlib.Path('models')/repo.split('/')[-1]; dst.mkdir(parents=True, exist_ok=True)
url = f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true'
meta = json.loads(subprocess.check_output(['curl','-fsSL',url]))
assert meta['sha'] == rev
files = [x for x in meta['siblings'] if x['rfilename'].endswith(('.json','.txt','.safetensors')) or x['rfilename'] in ('LICENSE','README.md')]
def ok(f, x):
    if not f.exists(): return False
    if 'lfs' in x:
        with f.open('rb') as h: return hashlib.file_digest(h,'sha256').hexdigest() == x['lfs']['sha256']
    b = f.read_bytes(); return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == x['blobId']
def get(x):
    f = dst/x['rfilename']
    if not ok(f, x):
        part = f.with_name(f.name+'.part')
        subprocess.run(['curl','-fsSL','--retry','5','-C','-','-o',part,f'https://huggingface.co/{repo}/resolve/{rev}/{f.name}'], check=True)
        assert ok(part, x), f'checksum mismatch: {f}'
        part.rename(f)
    return f.name
with cf.ThreadPoolExecutor(4) as ex:
    for n in ex.map(get, files): print('verified', n, flush=True)
(dst/'SOURCE.json').write_text(json.dumps(dict(repo=repo, sha=rev, files=files), indent=2))
