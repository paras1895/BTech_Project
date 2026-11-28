"""Download only the pinned publisher artifact. Never execute third-party code."""
import hashlib, pathlib, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = 'https://zenodo.org/api/records/15076626/files/phishinghook.zip/content'
SHA256 = 'a3a0adf6b344e142a84e7106b01389c483af710f7ddacc6bebbde8f322fdaf6d'
def main():
    target = ROOT/'data/raw/phishinghook.zip'; target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        print('Downloading 218 MB from the original Zenodo release.',flush=True)
        tmp = target.with_suffix('.download')
        with urllib.request.urlopen(URL,timeout=60) as r, tmp.open('wb') as f:
            while chunk := r.read(1024*1024): f.write(chunk)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != SHA256: raise ValueError('Publisher artifact hash mismatch')
        tmp.replace(target)
    if hashlib.sha256(target.read_bytes()).hexdigest() != SHA256: raise ValueError('Artifact hash mismatch; do not train')
    print('Verified original artifact:',target)
if __name__=='__main__': main()
