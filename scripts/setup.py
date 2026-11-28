"""Cross-platform local setup; run with Python 3.12+."""
import pathlib, subprocess, sys, venv
ROOT=pathlib.Path(__file__).resolve().parents[1]
if sys.version_info<(3,12):raise SystemExit('Install Python 3.12 or newer, then run this script again.')
directory=ROOT/'.venv'
if not directory.exists():venv.create(directory,with_pip=True)
python=directory/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
subprocess.run([str(python),'-m','pip','install','-r','requirements.txt'],cwd=ROOT,check=True)
subprocess.run([str(python),'-m','pip','install','-e','.','--no-deps'],cwd=ROOT,check=True)
print('Setup finished. Run: python scripts/start.py')
