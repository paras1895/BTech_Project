# """Launch the complete local application, with optional .env RPC settings."""
# import argparse, os, pathlib, subprocess, sys
# ROOT=pathlib.Path(__file__).resolve().parents[1]
# python=ROOT/'.venv'/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
# if not python.exists():raise SystemExit('Run python scripts/setup.py first.')
# p=ROOT/'.env'
# if p.exists():
#  for line in p.read_text().splitlines():
#   line=line.strip()
#   if not line or line.startswith('#') or '=' not in line:continue
#   key,value=line.split('=',1)
#   if key.startswith('PRESHIELD_'):os.environ.setdefault(key,value.strip().strip('\"\''))
# parser=argparse.ArgumentParser(description=__doc__)
# parser.add_argument('--port',type=int,default=8000)
# args=parser.parse_args()
# if not 1<=args.port<=65535:parser.error('Port must be 1–65535.')
# print(f'Open http://127.0.0.1:{args.port} — local EVM + trained ML work without RPC.',flush=True)
# try:
#  subprocess.run([str(python),'-m','uvicorn','backend.app:app','--host','127.0.0.1','--port',str(args.port)],cwd=ROOT,check=True)
# except KeyboardInterrupt:pass
"""Launch the complete local application, with hardcoded Sepolia RPC settings."""
import argparse
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

python = ROOT / '.venv' / (
    'Scripts/python.exe' if sys.platform == 'win32'
    else 'bin/python'
)

if not python.exists():
    raise SystemExit('Run python scripts/setup.py first.')

# ---------------------------------------------------------
# Sepolia RPC configuration
# ---------------------------------------------------------
#
# Replace YOUR_INFURA_API_KEY with your actual Infura API key.
#
# IMPORTANT:
# https://infura.io is Infura's website, NOT the JSON-RPC
# endpoint used by the analyzer.
#

os.environ.setdefault(
    'PRESHIELD_RPC_URL',
    'https://sepolia.infura.io/v3/b055153daa5548e682011accb32b0f56'
)

os.environ.setdefault(
    'PRESHIELD_TOKEN_REGISTRY',
    '{"0xc4863C969D7c1Ceef7b9D80591A94462f7a36c3a": "ERC20"}'
)

# os.environ.setdefault(
#     'PRESHIELD_RPC_URL',
#     ''
# )

# Optional settings
os.environ.setdefault('PRESHIELD_TOKEN_REGISTRY', '{}')
os.environ.setdefault('PRESHIELD_LABELS_FILE', '')

parser = argparse.ArgumentParser(description=__doc__)

parser.add_argument(
    '--port',
    type=int,
    default=8000
)

args = parser.parse_args()

if not 1 <= args.port <= 65535:
    parser.error('Port must be 1–65535.')

print(
    f'Open http://127.0.0.1:{args.port} — '
    'local EVM + trained ML work without RPC.',
    flush=True
)

print(
    'Sepolia RPC: configured through PRESHIELD_RPC_URL',
    flush=True
)

try:
    subprocess.run(
        [
            str(python),
            '-m',
            'uvicorn',
            'backend.app:app',
            '--host',
            '127.0.0.1',
            '--port',
            str(args.port)
        ],
        cwd=ROOT,
        check=True
    )
except KeyboardInterrupt:
    pass
