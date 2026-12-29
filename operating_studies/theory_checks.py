"""Small independent finite checks for Sections 4 to 6. These do not replace proofs."""
from itertools import combinations, product
from fractions import Fraction
from random import Random
from scipy.optimize import linprog

def weighted(rng):
    for k in range(900):
        # Empty intervals have zero contribution for every instruction.
        I = [(rng.randrange(8),rng.randrange(8),rng.randrange(1,30))
             for _ in range(rng.randint(1,12))]
        ends=sorted({b for a,b,p in I if a<=b})
        if not ends:
            continue
        M=rng.randint(1,4)
        def add(left,pt):
            return sum(p for a,b,p in I if left<a<=pt<=b)
        f=[add(-1,t) for t in ends]
        best=max(f)
        for h in range(2,min(M,len(ends))+1):
            f=[max((f[i]+add(ends[i],t) for i in range(h-2,j)),default=-1)
               for j,t in enumerate(ends)]
            best=max(best,max(f))
        # Exhaust all integer placements. Endpoints are integers.
        raw=max(sum(p for a,b,p in I if any(a<=t<=b for t in P))
                for P in combinations(range(8),M))
        assert raw==best, (I,M,best,raw)
    print('Weighted interval recursion vs. subset enumeration: 900 generated instances.')

def packing():
    count=designs=0
    # Work is in integer hundredths, time zero is the present boundary.
    for K,g,f,d,old in product((1,2,3),(1,2,3),(0,25,75),(2,3,4),(0,30)):
        designs+=1
        H=9+d
        bound=max(Fraction((old if t>=2 else 0)+sum(
            100 if t-i*g>=d else f if t-i*g>=1 else 0 for i in range(K)),t)
            for t in range(1,H+1))
        worst=Fraction(0)
        for n in range(K+1):
            for v in combinations(range(9),n):
                if any(b-a<g for a,b in zip(v,v[1:])):
                    continue
                count+=1
                jobs=[(0,2,old)]+[(a,a+s,w) for a in v for s,w in [(1,f),(d,100-f)]]
                # The densest window can start at a release and end at a deadline.
                density=max(Fraction(sum(w for r,q,w in jobs if r>=a and q<=b),b-a)
                     for a in {x[0] for x in jobs} for b in {x[1] for x in jobs} if a<b)
                assert density<=bound
                worst=max(worst,density)
        assert worst==bound
    print(f'Packed sequences vs. all contained windows: {designs} designs, {count} calendars.')

def three():
    # Variables wA,wB,wC,xB,xC. Current service is shared across both calendars.
    C=[[0,0,0,1,1],[1,1,0,-1,0],[1,0,1,0,-1],
       [0,0,1,0,-1],[0,1,0,-1,0],[0,-1,0,1,0],[0,0,-1,0,1]]
    b=[1,1,1,1,1,0,0]
    def solve(weights,bounds):
        return linprog([-x for x in weights]+[0,0],A_ub=C,b_ub=b,bounds=bounds,method='highs')
    for mask,val in enumerate((0,1,2,2,2,2,3,3)):
        a=solve([(mask>>i)&1 for i in range(3)],(0,None))
        assert a.success and abs(a.fun+val)<1e-10
    assert solve([0]*3,[(1,1)]*3+[(0,None)]*2).status==2
    for w in product(range(3),range(5),range(5)):
        v=[t/2 for t in w]
        a=solve([0]*3,[(t,t) for t in v]+[(0,None)]*2)
        expected=sum(max(v[0]+s-1,0) for s in v[1:])<=1
        assert a.status in (0,2) and bool(a.success)==expected
    print('Three classes: all subset maxima, the infeasible point and 75 grid points checked.')

def warning():
    # Units of 0.005. Conditions on A and B are the two service floors.
    for n,accuracy in product((0,1,4,5,10,20),(50,80,89,90,95,100)):
        actions=[(x>=160-n,200+n-x>=60-2*n) for x in range(201+n)]
        score=sum(max(sum(ok*(accuracy if j==i else 100-accuracy)
                           for i,ok in enumerate(act)) for act in actions) for j in (0,1))
        assert score==2*(accuracy if n<5 else 100)
    print('Binary notice vs. enumeration: 36 parameter pairs checked.')

if __name__=='__main__':
    weighted(Random(383))
    packing()
    three()
    warning()
