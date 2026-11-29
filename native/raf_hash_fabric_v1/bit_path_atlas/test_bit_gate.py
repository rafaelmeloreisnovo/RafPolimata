"""Hosted harness for freestanding C bit trace, no third-party dependency."""
import ctypes as C
import pathlib
import random
import subprocess
import tempfile
from atlas import analyze

P=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    lib=pathlib.Path(td)/'gate.so'
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-ffreestanding','-fno-builtin','-fPIC','-shared',str(P/'bit_gate.c'),'-o',str(lib)],check=True)
    f=C.CDLL(str(lib)).raf_atlas_word
    U=C.c_uint32; B=C.c_uint8
    f.argtypes=[U,U,U,U,C.POINTER(B),U,C.POINTER(U)]; f.restype=U
    rows=(B*192)(); out=U()
    def check(op,w,a,b,expected):
        assert f(op,w,a,b,rows,32,C.byref(out))==0
        assert out.value==expected
        carry=0
        for i in range(w):
            x,y,ci,co,z,src=rows[6*i:6*i+6]
            assert z==(expected>>i)&1
            assert x==(a>>src)&1
            if op==1:
                assert (src,y,ci)==(i,(b>>i)&1,carry)
                assert co==(x+y+carry)//2; carry=co
            elif op==2: assert (src,y,ci,co)==(i,(b>>i)&1,255,255)
            else: assert (src,y,ci,co)==((i+b)%w,255,255,255)
    rng=random.Random(633)
    for _ in range(10000):
        w=rng.randrange(1,33); m=(1<<w)-1
        a=rng.getrandbits(w); b=rng.getrandbits(w); r=rng.randrange(w)
        check(1,w,a,b,(a+b)&m); check(2,w,a,b,a^b)
        check(3,w,a,r,((a>>r)|(a<<(w-r)))&m)
    before=bytes(rows); prior=out.value
    for op,w,b,cap in [(0,32,0,32),(1,0,0,32),(1,33,0,33),(1,32,0,31),(3,32,32,32)]:
        assert f(op,w,0,b,rows,cap,C.byref(out))==1
        assert bytes(rows)==before and out.value==prior
    a=analyze(bytes(range(64)),trace=True)
    values={i:v for i,v,_ in a['sources']}
    for i,op,l,r,shift,z,d in a['events']:
        check({'add':1,'xor':2,'ror':3}[op],32,values[l],shift if op=='ror' else values[r],z)
        values[i]=z
    print('PASS_SCOPED: 30000 random word operations; 5 fail-closed; 792 BLAKE3 logical events replayed at bit level')
