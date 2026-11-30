import unittest
from vm import (Instruction as I, LEFT, RIGHT, WRITE0, WRITE1, JZ, CHOOSE, JUMP, EMIT0, EMIT1, HALT,
    DecodeError, gamma, read_gamma, encode_program, decode_program, encode_candidate, decode_candidate,
    Machine, EqualityVerifier)
from compiled_baseline import CompiledPair
from bounded_search import raw_codes, search

class EncodingTests(unittest.TestCase):
    def test_gamma_boundaries(self):
        for n in list(range(1,100))+[1023,1024,1025]:
            code=gamma(n)
            self.assertEqual(read_gamma(code+'11',0),(n,len(code)))
            for k in range(len(code)):
                with self.assertRaises(DecodeError): read_gamma(code[:k],0)
        for n in (0,-1,True):
            with self.assertRaises(ValueError): gamma(n)

    def test_exhaustive_short_strings(self):
        programs=[]; candidates=[]
        for bits in raw_codes(14):
            try: p=decode_program(bits)
            except DecodeError: pass
            else:
                self.assertEqual(encode_program(p),bits); programs.append(bits)
            try: p,tape=decode_candidate(bits)
            except DecodeError: pass
            else:
                self.assertEqual(encode_candidate(p,tape),bits); candidates.append(bits)
        for collection in (programs,candidates):
            self.assertTrue(collection)
            ordered=sorted(collection)
            self.assertFalse(any(b.startswith(a) for a,b in zip(ordered,ordered[1:])))

    def test_malformed_codes(self):
        invalid=['','1',gamma(2)+'1111',gamma(2)+'0110'+gamma(2),gamma(1000000)+'0000','x']
        for code in invalid:
            with self.assertRaises(DecodeError): decode_program(code)
        q=encode_candidate((I(HALT),),'')
        for bad in (q+'0',q[:-1],encode_program((I(HALT),))+gamma(3)+'1'):
            with self.assertRaises(DecodeError): decode_candidate(bad)

    def test_long_choices_and_jumps(self):
        p=(I(CHOOSE),I(JZ,4),I(EMIT1),I(JUMP,5),I(EMIT0),I(HALT))
        for b in range(20):
            tape='01'*b
            self.assertEqual(decode_candidate(encode_candidate(p,tape)),(p,tape))

class ExecutionTests(unittest.TestCase):
    def trace(self,p,choices,x,limit=100):
        a=Machine(p,choices,x); b=CompiledPair(p,choices,x)
        self.assertEqual(a.snapshot(),b.snapshot())
        for _ in range(limit):
            self.assertEqual(a.step(),b.step())
            self.assertEqual(a.snapshot(),b.snapshot())
            if a.status!='running': break
        return a

    def test_explicit_state_semantics(self):
        m=self.trace((I(LEFT),I(WRITE1),I(RIGHT),I(WRITE0),I(HALT)),'','')
        self.assertEqual(m.status,'accept')
        self.assertEqual(set(m.tape),{-1})
        self.assertEqual((m.program_steps,m.verifier_steps),(5,1))

    def test_branches_and_verifier(self):
        p=(I(CHOOSE),I(JZ,4),I(EMIT1),I(JUMP,5),I(EMIT0),I(HALT))
        for bit in ('0','1'):
            m=self.trace(p,bit+'10',bit)
            self.assertEqual((m.status,''.join(m.output),m.choice_cursor),('accept',bit,1))
            self.assertEqual(self.trace(p,bit,str(1-int(bit))).status,'reject')
        self.assertEqual(self.trace(p,'','').status,'reject')

    def test_loops_fallthrough_and_halt(self):
        self.assertEqual(self.trace((I(JUMP,0),),'','',20).status,'running')
        self.assertEqual(self.trace((I(EMIT1),),'','1').status,'reject')
        m=Machine((I(HALT),),'','')
        self.assertEqual(m.step(),'running')
        self.assertEqual(m.step(),'accept')
        with self.assertRaises(RuntimeError): m.step()

    def test_verification_is_resumable(self):
        m=Machine((I(EMIT1),I(HALT)),'','1')
        self.assertEqual([m.step() for _ in range(4)],['running','running','running','accept'])
        self.assertEqual((m.program_steps,m.verifier_steps),(2,2))
        class SlowVerifier:
            def __init__(self,x,y): self.left=10
            def step(self):
                self.left-=1
                return 'accept' if self.left==0 else 'running'
        m=Machine((I(HALT),),'','',SlowVerifier)
        for _ in range(10): self.assertEqual(m.step(),'running')
        self.assertEqual(m.step(),'accept')
        self.assertEqual(m.verifier_steps,10)

    def test_all_short_candidate_traces(self):
        count=0
        for bits in raw_codes(14):
            try: p,tape=decode_candidate(bits)
            except DecodeError: continue
            for x in ('','0','1'):
                self.trace(p,tape,x,20); count+=1
        self.assertGreater(count,100)

class SearchTests(unittest.TestCase):
    def test_accepted_witness_and_equal_schedule(self):
        a=search('1',14); b=search('1',14,backend='compiled')
        for key in ('status','limit','stage','code','witness','stats'):
            self.assertEqual(a[key],b[key])
        self.assertEqual((a['status'],a['witness']),('accepted','1'))
        self.assertTrue(all(s['allocated']<=2**s['stage'] for s in a['stats']['stages']))
        self.assertEqual(a['stats']['transitions'],a['stats']['program_steps']+a['stats']['verifier_steps'])

    def test_limits_are_inconclusive_and_identical(self):
        for kwargs,reason in [({'max_stage':7},'max_stage'),({'max_raw_codes':3},'max_raw_codes'),({'max_transitions':0},'max_transitions')]:
            a=search('1',**kwargs); b=search('1',backend='compiled',**kwargs)
            self.assertEqual((a['status'],a['limit']),('budget_exhausted',reason))
            self.assertEqual(a['stats'],b['stats'])

    def test_acceptance_on_global_boundary(self):
        r=search('',10)
        t=r['stats']['transitions']
        self.assertEqual(search('',10,max_transitions=t)['status'],'accepted')
        self.assertEqual(search('',10,max_transitions=t-1)['status'],'budget_exhausted')

    def test_invalid_inputs(self):
        for kwargs in ({'x':'2'},{'x':'','max_stage':-1},{'x':'','max_stage':True},{'x':'','backend':'unknown'}):
            with self.assertRaises(ValueError): search(**kwargs)

if __name__=='__main__': unittest.main()
