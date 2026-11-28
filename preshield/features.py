"""Versioned bytecode-only features shared by training and inference."""
import collections, hashlib, io, math, re
import cbor2

VERSION = 'opcode-frequency-v1'
NAMES = [f'opcode_{i:02x}_frequency' for i in range(256)] + ['log_code_bytes', 'log_instruction_count']

def strip_metadata(raw):
    if len(raw) < 4:
        return raw, False
    n = int.from_bytes(raw[-2:], 'big')
    if not 0 < n <= min(len(raw)-2, 4096):
        return raw, False
    trailer = raw[-n-2:-2]
    try:
        stream = io.BytesIO(trailer)
        value = cbor2.CBORDecoder(stream).decode()
        if stream.tell() == n and isinstance(value, dict) and any(k in value for k in ('solc','ipfs','bzzr0','bzzr1')):
            return raw[:-n-2], True
    except Exception:
        pass
    return raw, False

def extract(code):
    if not isinstance(code, str) or not re.fullmatch(r'(?:0x)?(?:[0-9a-fA-F]{2})*', code):
        raise ValueError('Invalid even-length hex bytecode')
    raw = bytes.fromhex(code.removeprefix('0x'))
    if len(raw) > 131072:
        raise ValueError('Bytecode exceeds analysis limit')
    body, stripped = strip_metadata(raw)
    ops = []; pc = 0; truncated = False
    while pc < len(body):
        op = body[pc]; ops.append(op)
        width = op-0x5f if 0x60 <= op <= 0x7f else 0
        truncated |= pc+1+width > len(body)
        pc += 1+width
    counts = collections.Counter(ops); total = max(1, len(ops))
    return {
        'values': [counts[i]/total for i in range(256)] + [math.log1p(len(body)), math.log1p(len(ops))],
        'runtime_hash': hashlib.sha256(raw).hexdigest(),
        'normalized_hash': hashlib.sha256(body).hexdigest(),
        'structural_group': hashlib.sha256(bytes(ops)).hexdigest(),
        'size_bytes': len(body), 'instruction_count': len(ops),
        'metadata_removed': stripped, 'truncated_push': truncated,
        'delegatecall': 0xf4 in ops, 'delegation_marker': raw.startswith(bytes.fromhex('ef0100')),
    }
