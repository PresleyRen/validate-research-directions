"""D15-R2.1 regression fixtures use synthetic evidence only."""
import unittest
from scripts import gate as g
from tempfile import TemporaryDirectory
from pathlib import Path
import json, copy

def run_checks():
    d=g.template()
    for k in g.BASE+['project','claim_version']: d[k]='Example '+k
    d['stage']='experiment'
    d['protocol']=dict.fromkeys(g.PROTOCOL,'fixed')
    d['challenge']=dict(dict.fromkeys(g.CHALLENGE,'checked'),increment='supported',route='theory',result_type='proof')
    d['review']=dict(state='resolved',reviewer='independent',evidence=['review.txt'],disposition='agreed')
    for k in g.D+g.C:
        d['gates'][k].update(status='na' if k in g.C else 'pass',criterion=k,kind='proof',reason='example',evidence=['input.txt'])
    with TemporaryDirectory() as tmp:
        a,b=[Path(tmp)/f/'decision.json' for f in ['a','b']]
        def save(f,record):
            f.parent.mkdir(exist_ok=True)
            f.write_text(json.dumps(record))
            (f.parent/'input.txt').write_text("evidence")
            (f.parent/'review.txt').write_text("check"+f.parent.name)
        def expect(name,condition):
            if not condition: raise RuntimeError(name)
        save(a,d); save(b,d)
        expect('closed theory without deployment',not g.audit(a)['blocked'])
        expect('two reports',not g.compare(a,b)['blocked'] and g.compare(a,b)['review_differs'])
        for k in g.BASE:
            altered=copy.deepcopy(d); altered[k]='changed'
            save(b,altered); expect('drift '+k,k in g.compare(a,b)['differences'])
        save(b,d); (b.parent/'input.txt').write_text('drift')
        expect('file drift',g.compare(a,b)['different_files']==['input.txt'])
        for k in g.D:
            altered=copy.deepcopy(d);altered['gates'][k].update(status='bounded',boundary='removed',retained='new')
            save(b,altered)
            expect(k+' boundary',(k not in g.audit(b)['blocked'])==(k in g.LIMITABLE))
        for n,(path,value,issue) in enumerate([
            ('gates.D02.status','partial','D02'),('gates.D05.kind','plan','D05'),('gates.D02.status','bounded','D02'),
            ('gates.C02.status','unknown','C02'),('gates.D08.evidence',['decision.json'],'D08'),
            ('gates.D04.evidence',['../a/input.txt'],'D04'),('gates.D12.evidence',['missing'],'D12'),
            ('challenge.increment','redundant','D02'),('challenge.increment','unresolved','D02'),
            ('challenge.result_type','exploratory','stage'),('review.state','conflict','review'),
            ('review.evidence',['input.txt'],'review'),('rules_sha256','old','identity'),
            ('challenge.basis','','D09'),('challenge.strongest_baseline','','D05'),
            ('protocol.quality_gate','','protocol')]):
            alt=copy.deepcopy(d); current=alt
            parts=path.split('.')
            for part in parts[:-1]: current=current[part]
            current[parts[-1]]=value;save(b,alt)
            expect(path+' '+str(value),issue in g.audit(b)['blocked'])
        e=copy.deepcopy(d)
        for k in g.D: e['gates'][k]['kind']='observation'
        save(b,e);expect('missing proof','stage' in g.audit(b)['blocked'])
        e['stage']='proposal';e['challenge'].update(result_type='exploratory',route='measurement')
        save(b,e);expect('pilot at proposal',not g.audit(b)['blocked'])
        for alias,canonical in [('QE','Q1'),('QR','Q2'),('q3','Q3'),('Q4','Q4')]:
            e=copy.deepcopy(d)
            e['tier'].update(target=alias,assessed=alias,basis='reviewed',next_check='boundary',evidence=['input.txt'])
            save(a,e)
            e['tier'].update(target=canonical,assessed=canonical)
            save(b,e)
            expect('normalized '+alias,not g.compare(a,b)['blocked'] and g.audit(a)['recorded_tier']==canonical)
        e['gates']['D02']['status']='partial'
        save(b,e)
        expect('no tier on incomplete evidence','tier' in g.audit(b)['blocked'] and g.audit(b)['recorded_tier']=='unrated')
        e=copy.deepcopy(d)
        e['tier'].update(target='QE',assessed='QR')
        save(b,e)
        expect('grade requires evidence','tier' in g.audit(b)['blocked'])
        e['tier'].update(assessed='unrated')
        save(b,e)
        expect('target only',g.audit(b)['target']=='Q1' and g.audit(b)['recorded_tier']=='unrated')
        e['tier'].update(assessed='Q5')
        save(b,e)
        expect('no fifth tier','tier' in g.audit(b)['blocked'])
        b.write_text('{"gates": {}, "gates": {}}')
        try: g.read(b)
        except ValueError as exc: expect('reject duplicate keys','duplicate key' in str(exc))
        else: raise AssertionError('duplicate key')

class ReviewLedgerTests(unittest.TestCase):
    def test_shared_contract(self):
        root = Path(__file__).resolve().parents[1]
        nested = root / "skills" / "discover-research-proposals"
        for name in g.RULES:
            self.assertEqual((root/name).read_bytes(), (nested/name).read_bytes(), name)

    def test_decision_cases(self):
        run_checks()
