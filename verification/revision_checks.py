"""Check worked examples, published tables and purchase calculations against the archived data.
From the repository root use python verification/revision_checks.py after installing
operating_studies/requirements.txt. This script only reads the supplied results.
Use python run.py --full in a separate copy of operating_studies to recalculate them.
"""
from pathlib import Path
import csv, re, sys
from statistics import mean, median
from fractions import Fraction as F
from math import isclose
from itertools import product
from scipy.optimize import linprog
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1]
rep = root/'operating_studies'
sys.path.insert(0,str(rep))
from certified_models import two_class_instance, model, solve

def read(name):
    with (rep/'results'/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))

def equal(a,b,tol=1e-8):
    assert isclose(float(a),float(b),rel_tol=0,abs_tol=tol), (a,b)

# Section 3. Electricity and work at unit conversion and one hour.
normal, called = 100+10, 100-20
assert (normal, called, normal-called,100-called,20-10)==(110,80,30,20,10)
# Section 4. Minimize the protected rate at the two recovery deadlines.
def bound(D,h=F(1),L=4,M=F(2,5)):
    return max([0,(L*M-h)/(L+1)]+[(k*M-h*((D+k)//(L+1)))/(k+D-1)
                                      for k in range(1,L+1)])
assert (bound(1),bound(4))==(F(2,5),F(3,25))
rows = read('calendar')
assert len(rows)==180
for r in rows:
    equal(r['z'],r['lp'])
def cal(name,D=36,h=.1,restart=0):
    x,=[r for r in rows if r['pattern']==name and int(r['D'])==D and
        float(r['h'])==h and float(r['restart'])==restart]
    return float(x['z']),int(x['overlap'])
a,b=F(44,840),F(4,360)
equal(cal('Recorded')[0],a)
assert cal('Recorded')[1]==3
equal(cal('Separated')[0],b)
equal(cal('Daily')[0],F(1,15))
for n in ['Recorded','Separated','Daily']:
    equal(cal(n,20)[0],.1)
equal(cal('Recorded',36,.1,.2)[0],F(68,840))
equal(cal('Recorded',36,.15)[0],F(6,840))
equal(cal('Separated',48)[0],0)
equal(cal('Recorded',48)[0],F(1,30))
print('Power, deadlines, all 180 calendar LP comparisons and sensitivity examples passed.')

# Sections 5 and 6. Independently minimize reserve with either a shared first
# decision or full notice. Variables are z and the two classes at each time.
def early_late(common):
    idx={}
    for j,t,i in product(range(2),range(4),range(2)):
        idx.setdefault((0 if common and t==0 else j,t,i),1+len(idx))
    def ix(j,t,i):return idx[(0 if common and t==0 else j,t,i)]
    n=len(idx)+1
    limits=[(0,None)]+[(0,0 if i==0 and t>=2 else (1,.5)[i]) for j,t,i in idx]
    G=[]; h=[]; W=[]; d=[]
    for j,capacity in enumerate([[1,0,2,2],[1,2,0,0]]):
        for t,c in enumerate(capacity):
            v=[0]*n
            v[0]=-1
            v[ix(j,t,0)]=v[ix(j,t,1)]=1
            G.append(v); h.append(c)
        for i in [0,1]:
            v=[0]*n
            for t in range(4):v[ix(j,t,i)]=1
            W.append(v); d.append(.8)
    fit=linprog([1]+[0]*(n-1),G,h,W,d,bounds=limits,method='highs')
    assert fit.success
    if common:
        equal(fit.x[ix(0,0,0)],.775)
        equal(fit.x[ix(0,0,1)],.25)
    return fit.fun
equal(early_late(True),F(1,40))
equal(early_late(False),0)
raw=tuple(map(min,zip((0,1,1),(1,.5,1.5))))
assert raw==(0,.5,1)
assert min(raw[-1],sum(raw[:2]))==.5
print('Two-queue decision with and without notice passed.')

# Section 7. Comparison of reported limits and actual late work by rule.
obs=read('offers')
assert len(obs)==132 and len({(r['day'],r['hour'],r['K']) for r in obs})==132
assert max(abs(float(r['error'])) for r in obs)<1e-8
first=[r for r in obs if r['K']=='1']
last=[r for r in obs if r['K']=='3']
assert len(first)==len(last)==44
assert round(mean(float(r['limit']) for r in first),5)==.53133
assert round(mean(float(r['limit']) for r in last),5)==.34003
for key,rate,count,late in [('urgent',.33333,0,.0),('calibration',.33548,4,.00009),
                            ('rounded',.34,25,.00455),('single',.5,44,.47062)]:
    assert {round(float(r[key]),5) for r in last}=={rate}
    assert sum(int(r[key+'_exceeds']) for r in last)==count
    assert sum(float(r[key])>float(r['limit'])+1e-8 for r in last)==count
    assert round(mean(float(r[key+'_overdue']) for r in last),5)==late
assert 1/F(34,100)-2==F(16,17)
assert (F(34,100)-F(1,3))/F(34,100)==F(1,51)
assert F(55,100)**3>F(1,10)
print('All four rows of Table 1, offer averages, critical fraction and percentage reduction passed.')

# Section 8. Direct capacity bound and optimized offer with and without old work.
assert (F(3,2)-F(3,10))/(2*F(65,100))==F(12,13)
for debt,target in [((.25,.3),F(12,13)),((0,0),1)]:
    nodes,jobs=two_class_instance(debt=debt)
    M=model(nodes,jobs,b=.9,z=.15,mode='frontier')
    info,sol=solve(M)
    assert sol.success
    equal(sol.x[M['design']],target)
    # Check each stated policy on both grid histories at each revelation.
    opening=[F(int(100*debt[i]),100)+s*target for i,s in enumerate((F(35,100),F(65,100)))]
    for e2,e3 in product([0,1],repeat=2):
        w=opening.copy()
        for t,e in enumerate([0,e2,e3,e3],1):
            if t==3 and e2:
                w[0]+=F(35,100)*target
                w[1]+=F(65,100)*target
            if t==1:x,y=(F(55,100) if debt[0] else F(35,100)),F(45,100)
            elif e:x,y=0,min(w[1],F(15,100))
            else:x,y=min(w[0],F(55,100)),min(w[1],F(45,100))
            assert x<=F(55,100) and y<=F(45,100)
            assert x+max(0,y-F(15,100))<=F(9,10)*(1-e)
            w[0]-=x;w[1]-=y
            assert min(w)>=0
            if t==3:metA=w[0]==0
        assert (metA and w[1]==0)==(not(e2 and e3))
p=F(15,100)*F(55,100)
assert p==F(825,10000) and 1-p==F(9175,10000)
cs=read('comparisons')
ok=[r for r in cs if r['design']=='grid' and r['opt']]
assert len(ok)==29
for spec,values in [('base',(1.54537,2.52356,1.55633)),('uniform_unit_cost',(1.01,)*3),
                    ('binding_conflict',(1.895,1.895,None)),('conflict_with_more_reserve',(1.8525,2.1425,2.0125))]:
    row,=[r for r in cs if r['label']==spec]
    for key,expected in zip(['opt','least','edf'],values):
        if expected is None:assert not row[key]
        else:assert round(float(row[key]),5)==expected
for key,med in [('least',38.76),('edf',1.67)]:
    assert round(median(100*(1-float(r['opt'])/float(r[key])) for r in ok),2)==med
assert 100*(18.81152705-18.77934618)/18.77934618 < .172
print('All four rows of Table 2, savings medians, conditional outcomes, offer limits and cost gap passed.')

# Section 9. Cost ceilings and the illustrative quote.
for r in read('prices'):
    gross=5000*int(r['m'])+24000
    assert gross==int(r['gross'])
    equal((gross-24*int(r['c']))/(1000*cal(r['pattern'])[0]),r['price_limit'])
assert round(46800/(1000*a))==893 and 46800/(1000*b)==4212
assert 46800/(1000*a)<1000<46800/(1000*b)
assert round(106800/(1000*a))==2039
print('All twelve price scenarios and the reserve purchase decision passed.')


# Additional checks for the worked examples. Prices use exact ratios.
from datetime import date
assert [date(2025,6,i).weekday() for i in (23,24,25)]==[0,1,2]
assert 110-80==30 and 100-80==20
assert F(20-10,2)==5 and 20-10==10 and 10+5+5==20
assert (F(34,100)-F(1,3))/F(34,100)==F(1,51)
assert round(46800-1000000*F(44,840))==-5581 and round(46800-1000000*F(4,360))==35689
assert F(15,100)*F(45,100)==F(675,10000)>F(1,10)-p
print('Morning schedule, offer reduction, path probability and both net margins passed.')

