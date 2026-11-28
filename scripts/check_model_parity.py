"""Validate browser/Python feature extraction and inference over the full corpus."""
import gzip,json,pathlib,subprocess
from preshield.features import extract
from preshield.ml import predict
ROOT=pathlib.Path(__file__).resolve().parents[1]
rows=[json.loads(v) for v in gzip.decompress((ROOT/'data/corpus/phishinghook_bytecodes.jsonl.gz').read_bytes()).splitlines()]
process=subprocess.Popen(['node','tests/model-parity.cjs'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
for row in rows:
 f=extract(row['code']);p=predict(row['code']);process.stdin.write(json.dumps({'code':row['code'],'values':f['values'],'status':p['status'],'score':p.get('score')})+'\n')
process.stdin.close();output=process.stdout.read();process.wait();(ROOT/'artifacts/metrics/model-parity.json').write_text(output);print(output);raise SystemExit(process.returncode)
