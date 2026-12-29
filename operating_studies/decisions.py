"""Operating comparisons. Dates, production records and the cost designs are separate."""
from pathlib import Path
import os,json
import numpy as np,pandas as pd
from scipy.optimize import linprog
from scipy.sparse import vstack,csr_matrix
from extended_studies.holdout_validation import load_panel,catalog
from run_studies import actual_success
from certified_models import two_class_instance,model,solve
from run_controls import conflict
from collections import defaultdict
os.chdir(Path(__file__).resolve().parent)
out=Path('results');out.mkdir(exist_ok=True)
def timing():
    records=pd.read_csv('events.csv',parse_dates=['date'])
    assert records.duration.eq(4).all()
    calendars={'Recorded':(records.date-records.date.min()).dt.days.tolist(),
               'Separated':[0,7,15,22,30,37],'Daily':list(range(6))}
    rows=[]
    for name,days in calendars.items():
        for D in [12,20,24,30,36,40,48,60,72,96]:
            start=np.array(days)*24;rel=start+4;due=rel+D;H=due.max()
            normal=np.ones(H)
            for s in start: normal[s:s+4]=0.
            edges=[(j,t) for j in range(6) for t in range(rel[j],due[j])]
            A=np.zeros((H,len(edges)+1));E=np.zeros((6,len(edges)+1));A[:,-1]=-1
            for i,(j,t) in enumerate(edges):A[t,i]=E[j,i]=1
            c=np.zeros(len(edges)+1);c[-1]=1
            for h in [.05,.1,.15]:
                for loss in [0.,.2]:
                    w=4*(1+loss)
                    z,u,v=max([(0.,0,0)]+[((w*((rel>=a)&(due<=b)).sum()-h*normal[a:b].sum())/(b-a),a,b) for a in rel for b in due if a<b])
                    sol=linprog(c,A,h*normal,E,np.full(6,w),method='highs')
                    assert sol.success and abs(sol.fun-z)<1e-8
                    left=np.zeros(6);overlap=0
                    for t in range(H):
                        if t in start[1:] and sum(left)>1e-8:overlap+=1
                        left[rel==t]=w
                        free=h*normal[t]+z
                        for i in np.flatnonzero(left>1e-12):
                            q=min(free,left[i]);left[i]-=q;free-=q
                        assert left[due<=t+1].sum()<1e-8
                    rows.append(dict(pattern=name,D=D,h=h,restart=loss,z=z,lp=sol.fun,a=u,b=v,normal_hours=int(sum(normal[u:v])),overlap=overlap))
    f=pd.DataFrame(rows);f.to_csv(out/'calendar.csv',index=False)
    k=f[(f.h==.1)&(f.restart==0)&(f.D==36)].set_index('pattern')
    print(k)
    assert k.loc['Recorded','overlap']==3 and abs(k.loc['Recorded','z']-4.4/84)<1e-9
    rows=[]
    for m in [6,18]:
        for c in [0,300]:
            for name,r in k.iterrows():
                G=m*5000+24000
                rows.append(dict(pattern=name,m=m,c=c,gross=G,price_limit=(G-24*c)/(r.z*1000)))
    pd.DataFrame(rows).to_csv(out/'prices.csv',index=False)

def overdue(jobs,r,K):
    wait=[];missed=0.
    for t in range(1,K+3):
        free=.25;used=defaultdict(float)
        wait.extend([j['deadline'],t,j['pod'],j['beta']*r,j['rate']] for j in jobs if j['release']==t)
        for v in sorted(wait):
            q=min(free,v[3],max(0,v[4]-used[v[2]]))
            free-=q;used[v[2]]+=q;v[3]-=q
        missed+=sum(v[3] for v in wait if v[0]==t)
        wait=[v for v in wait if v[0]>t and v[3]>1e-13]
    return missed
def replay():
    panel,days=load_panel()
    W=json.loads(Path('hourly_trace/calibration.json').read_text())['normalizer_GPU_hours']
    eligible=panel[(panel.priority_class=='LP')&panel.job_type_public.isin(['training','offline_inference'])&(panel.used_gpu_hours>0)]
    frac=eligible[eligible.job_type_public=='offline_inference'].groupby('t').used_gpu_hours.sum()/eligible.groupby('t').used_gpu_hours.sum()
    print(W,frac.iloc[:24].max(),frac.iloc[24:].agg(['min','max']))
    base=pd.read_csv('extended_studies/holdout_results.csv').query("design=='base'").set_index(['day','hour','calls'])
    rows=[]
    for day in days:
        for hour in range(22):
            i=(day-109)*24+hour
            for K in (1,2,3):
                jobs,cap=catalog(panel,i,K,W)
                v=base.loc[day,hour,K];f=list(frac.loc[i:i+K-1])
                d=max([K/(K+2)]+[(j+q)/(j+2) for j,q in enumerate(f)])
                lim=min(cap,.25/d)
                assert abs(lim-v.frontier)<1e-8 and cap==1 and abs(v.reserve-.25*d)<1e-8
                assert abs(d-(K-1+f[-1])/(K+1))<1e-8
                assert eligible[eligible.t.between(i,i+K-1)].groupby('pod_id').gpu_request.nunique().max()==1
                row=dict(day=day,hour=hour,K=K,limit=lim,rate=v.reserve,f_last=f[-1],error=abs(lim-v.frontier))
                def rule(q):return .25/max(K/(K+2),(K-1+q)/(K+1))
                for k,r in [('urgent',rule(1)),('calibration',rule(frac.iloc[:24].max())),('rounded',.34),('single',.50)]:
                    row[k]=r;row[k+'_exceeds']=int(r>lim+1e-8);row[k+'_overdue']=overdue(jobs,r,K)
                rows.append(row)
    g=pd.DataFrame(rows);g.to_csv(out/'offers.csv',index=False)
    print(g.groupby('K').limit.mean());f=g[g.K==3]
    print(f.mean().to_string())
    assert [f[k+'_exceeds'].sum() for k in ['urgent','calibration','rounded','single']]==[0,4,25,44]
    assert f.urgent_overdue.max()<1e-8

def policies():
    rows=[]
    for data,kind in [('matched_results','grid'),('control_results','control')]:
        for row in json.loads(Path(data+'.json').read_text()):
            label=row['label']
            if kind=='grid':
                cfg=row['inputs'].copy();b=cfg.pop('b');z=cfg['z'];n,j=two_class_instance(**cfg)
            else:
                z,b=row['z'],row['b']
                if label=='uniform_unit_cost':
                    n,j=two_class_instance(z=z,eligibility='both')
                    for v in n.values():v['prices']=[1.,1.]
                else:n,j=conflict(z)
            M=model(n,j,b=b,z=z);a,x=solve(M);r=dict(label=label,design=kind,z=z,b=b)
            if not x.success:
                assert x.status==2 and row['causal']['status']==2;rows.append(r);continue
            v=a['value']; assert abs(v-row['causal']['value'])<1e-7
            r.update(opt=v,actual=actual_success(M,x)[0])
            S=model(n,j,b=b,z=z,mode='current');a0,s=solve(S);assert s.success
            L={**M,'A':vstack([M['A'],csr_matrix(S['c'].reshape(1,-1))]),'L':np.r_[M['L'],-np.inf],'U':np.r_[M['U'],s.fun]}
            aa,xx=solve(L);assert xx.success
            r['least']=aa['value']
            r['least_saving']=100*(1-v/aa['value'])
            root=(0,);rem=[n[root]['local'],z];fixed={};rates=n[root]['rates'].copy()
            for i,job in sorted(enumerate(j),key=lambda t:(t[1]['deadline'],t[0])):
                if job['release']!=1:continue
                lin=job.get('lineage',i)
                w=job['work']+job.get('coef',0)*job.get('r',0)
                for k in sorted(job.get('elig',[0,1]),key=lambda k:n[root]['prices'][k]):
                    q=min(w,rem[k],rates[lin]);w-=q;rem[k]-=q;rates[lin]-=q;fixed[root,i,k]=q
            ab,xb=solve(M,root_fixed=fixed)
            if xb.success:r.update(edf=ab['value'],edf_saving=100*(1-v/ab['value']))
            else:assert xb.status==2
            rows.append(r)
    f=pd.DataFrame(rows);f.to_csv(out/'comparisons.csv',index=False)
    g=f[f.design=='grid'];print(f.iloc[[0,-3,-2,-1]].to_string());print(g[['least_saving','edf_saving']].median())
    assert len(g)==32 and g.opt.count()==g.edf.count()==29
    assert abs(g.least_saving.median()-38.76236471)<1e-6 and abs(g.edf_saving.median()-1.67252446)<1e-6
if __name__=='__main__':timing();replay();policies()
