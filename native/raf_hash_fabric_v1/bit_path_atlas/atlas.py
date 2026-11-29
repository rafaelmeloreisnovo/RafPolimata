"""Hosted deterministic BLAKE3 bit-path atlas. Model, not ISA or timing proof."""
import argparse
import hashlib
import json
import struct
from collections import Counter

MASK = (1 << 32) - 1
IV = (0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
      0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19)
PERM = (2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8)
GROUPS = ((0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15),
          (0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14))

class Atlas:
    def __init__(self, trace=False):
        self.count = Counter()
        self.events = [] if trace else None
        self.sources = [] if trace else None
        self.serial = 0
        self.depth = 0
        self.nodes = 0

    def source(self, v, locator=None):
        self.serial += 1
        if self.sources is not None: self.sources.append([self.serial,v,locator])
        return (v, 0, self.serial)

    def op(self, kind, a, b):
        x, y = a[0], b[0] if kind != 'ror' else b
        if kind == 'add': z = (x + y) & MASK
        elif kind == 'xor': z = x ^ y
        elif kind == 'ror': z = ((x >> y) | (x << (32-y))) & MASK
        else: raise ValueError(kind)
        d = 1 + max(a[1], b[1] if kind != 'ror' else 0)
        self.serial += 1
        self.count[kind] += 1
        self.depth = max(self.depth, d)
        if self.events is not None:
            self.events.append([self.serial,kind,a[2],b[2] if kind != 'ror' else None,y if kind == 'ror' else None,z,d])
        return (z,d,self.serial)

    def compress(self, cv, m, counter, length, flags):
        self.nodes += 1
        self.count['compression'] += 1
        v = list(cv) + [self.source(x) for x in (*IV[:4], counter & MASK, counter >> 32, length, flags)]
        p = list(range(16))
        for _ in range(7):
            for i,(a,b,c,d) in enumerate(GROUPS):
                for j,r,s in ((0,16,12),(1,8,7)):
                    v[a] = self.op('add',self.op('add',v[a],v[b]),m[p[2*i+j]])
                    v[d] = self.op('ror',self.op('xor',v[d],v[a]),r)
                    v[c] = self.op('add',v[c],v[d])
                    v[b] = self.op('ror',self.op('xor',v[b],v[c]),s)
            p = [p[k] for k in PERM]
        return [self.op('xor',v[i],v[i+8]) for i in range(8)]

    def hash(self, data):
        if self.serial: raise ValueError('one workload per atlas')
        def initial(): return [self.source(x) for x in IV]
        def subtree(start, size, idx, root):
            if size <= 1024:
                cv = initial()
                blocks = max(1,(size+63)//64)
                for k in range(blocks):
                    block = data[start+64*k:start+min(size,64*(k+1))]
                    words = [self.source(x, [start+64*k+4*j, max(0,min(4,len(block)-4*j))]) for j,x in enumerate(struct.unpack('<16I',block.ljust(64,b'\0')))]
                    flags = (1 if k == 0 else 0) | ((2|root) if k == blocks-1 else 0)
                    cv = self.compress(cv,words,idx,len(block),flags)
                return cv
            chunks = (size+1023)//1024
            left = 1 << ((chunks-1).bit_length()-1)
            a = subtree(start,left*1024,idx,0)
            b = subtree(start+left*1024,size-left*1024,idx+left,0)
            return self.compress(initial(),a+b,0,64,4|root)
        out = subtree(0,len(data),0,8)
        return struct.pack('<8I',*(x[0] for x in out))


def analyze(data, flip=None, trace=False):
    if len(data) > 1048576 or (trace and len(data) > 4096):
        raise ValueError('bounded workload; trace <=4096 bytes, summary <=1 MiB')
    if flip is not None and not 0 <= flip < 8*len(data):
        raise ValueError('invalid input bit')
    a = Atlas(trace or flip is not None)
    if flip is not None and len(data) > 4096: raise ValueError('flip <=4096 bytes')
    digest = a.hash(data)
    result = dict(schema='rafpolimata.bit-path-atlas.v1', scope='logical-word-DAG/unkeyed-32',
                  input_sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), digest=digest.hex(),
                  operations=dict(a.count), critical_path_unit_ops=a.depth,
                  isa_trace=None, hardware_cycles=None, claim_allowed=False)
    if flip is not None:
        changed = bytearray(data); changed[flip//8] ^= 1 << (flip%8)
        b = Atlas(True); other = b.hash(changed)
        if len(a.events) != len(b.events): raise RuntimeError('trace shape divergence')
        delta = [[x[0], x[5]^y[5]] for x,y in zip(a.events,b.events) if x[5]!=y[5]]
        result['bit_flip'] = dict(input_bit=flip, changed_events=len(delta), output_hamming=sum((x^y).bit_count() for x,y in zip(digest,other)), event_xor_masks=delta)
    if trace:
        result['events'] = a.events
        result['sources'] = a.sources
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--size',type=int,default=1024)
    p.add_argument('--flip',type=int)
    p.add_argument('--trace',action='store_true')
    args = p.parse_args()
    if not 0 <= args.size <= 1048576: p.error('size outside bound')
    print(json.dumps(analyze(bytes(i%251 for i in range(args.size)),args.flip,args.trace),sort_keys=True))

if __name__ == '__main__': main()
