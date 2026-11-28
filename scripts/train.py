"""Reproduce training on the distributed frozen corpus and held-out split."""
import pathlib, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
python=ROOT/'.venv'/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
if not python.exists():raise SystemExit('Run python scripts/setup.py first.')
log=ROOT/'artifacts/metrics/ml-training.log'
log.parent.mkdir(parents=True,exist_ok=True)
with log.open('w',encoding='utf-8') as output:
 process=subprocess.Popen([str(python),'-u','-m','experiments.train_ml'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8')
 for line in process.stdout:
  print(line,end='',flush=True);output.write(line);output.flush()
 if process.wait():raise SystemExit('Training failed. Inspect artifacts/metrics/ml-training.log; no successful result is claimed.')
subprocess.run([str(python),'-m','scripts.ml_report'],cwd=ROOT,check=True)
print('Models, predictions, metrics and figures saved. Restart the application to reload fitted artifacts.')
