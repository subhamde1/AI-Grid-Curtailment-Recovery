from pathlib import Path
from itertools import product
from time import perf_counter
import sys,json,hashlib,resource
import numpy as np
from certified_models import model,solve,constraint_generation,two_class_instance
from multistage_structure import rank_backward,reserve_rank,robust_lp

ROOT=Path(__file__).resolve().parent
PRIOR=ROOT.parent

def actual_success(M,ans):
    if not ans.success:return None
    good=[]
    for leaf,i in M['yi'].items():
        passed=True
        for j,w in enumerate(M['jobs']):
            if leaf[:len(w.get('birth',()))]!=w.get('birth',()):continue
            total=sum(ans.x[ix] for (ctx,n,jj,k),ix in M['ix'].items() if jj==j and (ctx is None or ctx==leaf) and leaf[:len(n)]==n and M['nodes'][n]['t']<=w['deadline'])
            r=ans.x[M['design']] if M['mode']=='frontier' else w.get('r',0)
            if total<w['work']+w.get('coef',0)*r-1e-8:passed=False
        if passed:good.append(leaf)
    return sum(M['nodes'][l]['prob'] for l in good),good

def small():
    spec=json.loads((ROOT/'study_specification.json').read_text());base=spec['base'];configs=[('base',base.copy())]
    for key,vals in spec['one_factor_ranges'].items():
        for v in vals:
            if v==base[key]:continue
            cfg={**base,key:v};configs.append((f'{key}_{v}',cfg))
    keys=list(spec['crossed_ranges'])
    for vals in product(*(spec['crossed_ranges'][k] for k in keys)):
        cfg={**base,**dict(zip(keys,vals))};configs.append(('cross_'+'_'.join(map(str,vals)),cfg))
    out=[];maxerror=0.;rankchecks=0
    for label,cfg in configs:
        args={k:v for k,v in cfg.items() if k!='b'};nodes,jobs=two_class_instance(**args);b=cfg['b'];z=cfg['z']
        row=dict(label=label,inputs=cfg)
        costM=model(nodes,jobs,b=b,z=z,mode='cost');row['causal'],sol=solve(costM)
        row['foresight'],fsol=solve(model(nodes,jobs,b=b,z=z,mode='cost',foresight=True))
        row['reserve'],rsol=solve(model(nodes,jobs,b=b,z=z,mode='reserve'))
        row['foresight_reserve'],rr=solve(model(nodes,jobs,b=b,z=z,mode='reserve',foresight=True))
        row['frontier'],fs=solve(model(nodes,jobs,b=b,z=z,mode='frontier'))
        ns,js=two_class_instance(**{**args,'debt':(0,0)})
        row['static_frontier'],ss=solve(model(ns,js,b=b,z=z,mode='frontier'))
        shieldM=model(nodes,jobs,b=b,z=z,mode='current');row['shield_first'],sh=solve(shieldM)
        if sh.success:
            fixed={(n,j,k):float(sh.x[i]) for (ctx,n,j,k),i in shieldM['ix'].items() if len(n)==1}
            row['shield'],s=solve(costM,root_fixed=fixed)
            if s.success:row['shield_success']=actual_success(costM,s)[0]
        if sol.success:
            row['cuts'],cs=constraint_generation(costM,batch=2)
            assert cs.success and abs(row['cuts']['value']-row['causal']['value'])<1e-7
            maxerror=max(maxerror,abs(row['cuts']['value']-row['causal']['value']))
            row['success'],good=actual_success(costM,sol);assert row['success']>=b-1e-8
            row['actions']=[dict(history=list(n),job=j,channel=k,quantity=float(sol.x[i])) for (ctx,n,j,k),i in costM['ix'].items() if sol.x[i]>1e-9]
            # Independent rank verification for the actual selected-success tree.
            initial=np.array(cfg['debt'])+np.array([cfg['urgency'],1-cfg['urgency']])*cfg['r']
            F,R=rank_backward(nodes,z,good);assert F[(0,)] is not None and np.all(np.r_[initial,initial.sum()]<=F[(0,)]+1e-7);rankchecks+=1
            row['rank_root']=F[(0,)].tolist();row['tail_rank_root']=R[(0,)].tolist();row['selected_leaves']=[list(l) for l in good]
            row['initial_debt']=initial.tolist()
            if row['foresight']['status']==0:assert row['foresight']['value']<=row['causal']['value']+1e-7
            if row.get('shield',{}).get('status')==0:assert row['shield']['value']>=row['causal']['value']-1e-7
        for key in ('frontier','static_frontier'):
            if row[key]['status']==0:row[key]['commitment']=-row[key]['value']
        if row['reserve']['status']==0 and row['foresight_reserve']['status']==0:
            row['reserve_premium']=row['reserve']['value']-row['foresight_reserve']['value'];assert row['reserve_premium']>=-1e-7
        out.append(row);print(label,{k:row[k].get('value') for k in ('causal','foresight','reserve','frontier')},flush=True)
    (ROOT/'matched_results.json').write_text(json.dumps(out,indent=2))
    validation=dict(configurations=len(out),rank_selected_policy_checks=rankchecks,max_cut_vs_extensive_error=maxerror,feasible_cost_cases=sum(r['causal']['status']==0 for r in out),infeasible_cost_cases=[r['label'] for r in out if r['causal']['status']!=0])
    (ROOT/'matched_verification.json').write_text(json.dumps(validation,indent=2))
    return out

if __name__=='__main__':small()
