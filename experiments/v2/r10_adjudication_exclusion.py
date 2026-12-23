"""Zero calls, DEVELOPMENT. Accuracy with the adjudicated label cells excluded, and on pre-adjudication labels (git bff184b^),
full (repair) arm; plus gpt-6-luna v2.1 pilot answers identical to the null contract. Writes results_r10_adjudication_exclusion.json."""
import json,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/"experiments/v2"))
import s1_salvage as S, v2_splits
def old(split):
  f={'pilot':'benchmarks/pilot/cases.jsonl','heldout':'benchmarks/heldout/cases.jsonl','transfer':'benchmarks/transfer/cases.jsonl'}[split]
  out=subprocess.run(['git','show',f'bff184b^:{f}'],capture_output=True,text=True,encoding='utf-8',cwd=R).stdout
  return {d['id']:d['labels'] for d in map(json.loads,filter(None,out.splitlines()))}
def spec(pfx,tg,n,r):
  p=R/f"experiments/v2/{pfx}_{n}{tg}_r{r}.json"; return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None
OUT={}
for n in ('pilot','heldout','transfer'):
  s=v2_splits.get(n); lab={i['id']:i['labels'] for i in s.items}
  try: o=old(n)
  except Exception as e: print(n,'no old',e); continue
  for g in s.regimes:
    keep=[k for k in lab if k in o and o[k][g]==lab[k][g]]; ch=len(lab)-len(keep)
    def cnt(P): return sum(P[g][k]==lab[k][g] for k in keep), sum(P[g][k]==o.get(k,lab[k])[g] for k in lab)
    rows={'null':S.answers(s,S.contracts(s,{},'none'))}
    for m,(pfx,tg) in S.MODELS.items():
      for r in (0,1):
        sp=spec(pfx,tg,n,r)
        if sp is not None: rows[f'{m} r{r} full']=S.answers(s,S.contracts(s,sp,'full'))
    for tag in ('qwen3-8b','qwen35-4b'):
      for r in (0,1):
        sp=spec('specs_v21','_'+tag,n,r)
        if sp is not None: rows[f'{tag} r{r} full']=S.answers(s,S.contracts(s,sp,'full'))
    print(f'== {n} {g}: changed {ch}, kept {len(keep)}')
    for k,P in rows.items():
      a,b=cnt(P); print(f'  {k:22s} kept {a}/{len(keep)}  pre-adj {b}/{len(lab)}')
      OUT.setdefault(f'{n}/{g}',{'changed':ch,'kept':len(keep),'n':len(lab),'rows':{}})['rows'][k]={'correct_kept':a,'correct_pre_adjudication':b,'correct_current':sum(P[g][x]==lab[x][g] for x in lab)}

s=v2_splits.get('pilot'); N=S.answers(s,S.contracts(s,{},'none')); same={}
for r in (0,1):
  P=S.answers(s,S.contracts(s,spec('specs_v21','','pilot',r),'full'))
  same[f'r{r}']={g:sum(P[g][k]==N[g][k] for k in N[g]) for g in s.regimes}
OUT['luna_v21_pilot_full_identical_to_null_of_181']=same
from routepit.v2.provenance import stamp, write_result
write_result(R/"experiments/v2/results_r10_adjudication_exclusion.json",{"note":"zero calls; DEVELOPMENT; pre-adjudication labels from git bff184b^",**OUT},stamp("R10-adjudication-exclusion","transfer",[],model="mixed",prompt_id="COMPILER_V2_1"))
