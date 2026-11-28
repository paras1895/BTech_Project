"""Exercise real UI controllers against a temporary HTTP server and local EVM.

The DOM is a minimal Node harness, not a browser or MetaMask. No public RPC is used.
"""
import json, os, pathlib, socket, subprocess, sys, time, urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'artifacts/metrics'
OUT.mkdir(parents=True,exist_ok=True)
with socket.socket() as port_socket:
    port_socket.bind(('127.0.0.1',0))
    port=port_socket.getsockname()[1]
env=os.environ.copy()
for key in ('PRESHIELD_RPC_URL','PRESHIELD_LABELS_FILE','PRESHIELD_TOKEN_REGISTRY'):
    env.pop(key,None)
base=f'http://127.0.0.1:{port}'
with (OUT/'application-server-test.log').open('w') as log:
    server=subprocess.Popen([sys.executable,'-m','uvicorn','backend.app:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    try:
        started=time.monotonic()
        while True:
            if server.poll() is not None:raise RuntimeError('Temporary API did not start; inspect application-server-test.log')
            try:
                with urllib.request.urlopen(base+'/api/health',timeout=1) as response:
                    if json.load(response)['status']=='ok':break
            except OSError:pass
            if time.monotonic()-started>45:raise TimeoutError('API startup timeout')
            time.sleep(.1)
        print('Temporary local server ready. Running UI-controller → HTTP → EVM/model checks.',flush=True)
        result=subprocess.run(['node','tests/ui_integration.cjs',base],cwd=ROOT,env=env,text=True,capture_output=True,timeout=180)
        output=result.stdout+result.stderr
        (OUT/'application-flow-tests.txt').write_text(output)
        print(output,end='',flush=True)
        if result.returncode:raise SystemExit(result.returncode)
    finally:
        server.terminate()
        try:server.wait(timeout=5)
        except subprocess.TimeoutExpired:server.kill();server.wait(timeout=5)
