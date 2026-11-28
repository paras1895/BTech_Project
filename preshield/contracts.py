"""Recognize our compiled test fixtures, including explicit immutable locations."""
import functools, json, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=4)
def artifact(name):return json.loads((ROOT/'artifacts/contracts'/f'{name}.json').read_text())
def identify(code):
    try:raw=bytes.fromhex(code.removeprefix('0x'))
    except ValueError:return None
    for name in ['DemoToken','DemoNFT','DemoVault']:
        a=artifact(name);template=bytes.fromhex(a['runtime'][2:])
        if len(raw)!=len(template):continue
        candidate=bytearray(raw);expected=bytearray(template)
        for refs in a.get('immutableReferences',{}).values():
            for r in refs:
                start,length=r['start'],r['length'];candidate[start:start+length]=b'\0'*length;expected[start:start+length]=b'\0'*length
        if candidate==expected:return name
    return None
