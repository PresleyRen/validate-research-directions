"""Check a proposal evidence ledger, never grade science automatically."""
import sys,json
from pathlib import Path
from hashlib import sha256
D=['D%02d'%i for i in range(1,16)]
C=['C%02d'%i for i in range(1,6)]
B={'D02','D07','D08','D10','D14'}
keys='question scope pilot falsifier negative journal'.split()
def template():
 return {**dict.fromkeys(keys,''),'gates':{k:dict(status='unknown',reason='',evidence=[],boundary='') for k in D+C}}
def filled(v):return isinstance(v,str) and bool(v.strip())
def check(p):
 d=json.loads(p.read_text(encoding='utf8'));g=d['gates']
 if not isinstance(g,dict) or set(g)!=set(D+C):sys.exit('Expected D01-D15 and C01-C05')
 issues=[k for k in keys if not filled(d.get(k))];bounded=[];files={}
 for k in D+C:
  a=g[k];s=a.get('status');ev=a.get('evidence')
  ok=filled(a.get('reason'))
  if s=='na' and k in C:
   if not ok:issues.append(k)
   continue
  if s=='bounded' and k in B and filled(a.get('boundary')):bounded.append(k)
  elif s!='pass':ok=False
  if not isinstance(ev,list) or not ev:ok=False
  else:
   for x in ev:
    if not filled(x) or Path(x).is_absolute():ok=False;continue
    f=(p.parent/x).resolve()
    if not f.is_relative_to(p.parent.resolve()) or f==p.resolve() or not f.is_file() or not f.stat().st_size:ok=False
    elif x not in files:
     h=sha256()
     with f.open('rb') as stream:
      for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
     files[x]=h.hexdigest()
  if not ok:issues.append(k)
 print(json.dumps(dict(blocked=issues,bounded=bounded,sha256=files,meaning='Structural check only. Review evidence manually.'),ensure_ascii=False,indent=2))
 return int(bool(issues))
if __name__=='__main__':
 if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('init','check'):sys.exit('python3 gate.py init|check decision.json (Python 3.10+)')
 p=Path(sys.argv[2])
 if sys.argv[1]=='init':
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('x',encoding='utf8') as f:json.dump(template(),f,indent=2)
 else:sys.exit(check(p))
