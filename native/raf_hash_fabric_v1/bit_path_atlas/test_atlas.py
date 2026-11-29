import json
import pathlib
import unittest
from atlas import analyze

class Tests(unittest.TestCase):
    def test_vectors(self):
        vectors = pathlib.Path(__file__).with_name('vectors.txt').read_text().splitlines()
        self.assertEqual(len(vectors),35)
        for line in vectors:
            n,h = line.split(); n=int(n)
            self.assertEqual(analyze(bytes(i%251 for i in range(n)))['digest'],h,n)
    def test_graph(self):
        a=analyze(bytes(range(64)),0,True)
        self.assertEqual(a,analyze(bytes(range(64)),0,True))
        self.assertEqual(a['operations'],dict(compression=1,add=336,xor=232,ror=224))
        nodes={x[0]: (x[1],0) for x in a['sources']}
        mask=(1<<32)-1
        for i,op,l,r,shift,z,d in a['events']:
            self.assertNotIn(i,nodes); self.assertLess(l,i)
            x,ld=nodes[l]
            if op=='ror': expected=((x>>shift)|(x<<(32-shift)))&mask; rd=0
            else:
                self.assertLess(r,i); y,rd=nodes[r]
                expected=(x+y)&mask if op=='add' else x^y
            self.assertEqual((z,d),(expected,1+max(ld,rd)))
            nodes[i]=(z,d)
        self.assertEqual(a['critical_path_unit_ops'],max(d for _,d in nodes.values()))
        self.assertGreater(a['bit_flip']['changed_events'],0)
        self.assertIsNone(a['hardware_cycles'])
    def test_tree(self):
        for n,c in [(0,1),(64,1),(65,2),(1024,16),(1025,18),(2048,33),(3073,52)]:
            self.assertEqual(analyze(bytes(n))['operations']['compression'],c)
    def test_reject(self):
        for data,flip,trace in [(b'',0,False),(b'a',8,False),(b'a',-1,False),(bytes(4097),None,True),(bytes(4097),0,False),(bytes(1048577),None,False)]:
            with self.assertRaises(ValueError): analyze(data,flip,trace)
if __name__=='__main__': unittest.main()
