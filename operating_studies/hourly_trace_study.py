"""Trace-calibrated hourly recovery cohorts and exact causal finite-tree control.

Observed marks and temporal ordering are preserved. Grid calls, interruption
permissions, recovery deadlines, headroom and channel prices are counterfactual.
Reliability is conditional on each fixed observed workload panel, not an estimate
of real production reliability. Source used_gpu_hours is an occupation proxy.
"""
from pathlib import Path
from collections import defaultdict
from itertools import product
import json,time,sys
import numpy as np,pandas as pd
from scipy.optimize import milp,Bounds,LinearConstraint,linprog
from scipy.sparse import coo_matrix

ROOT=Path(__file__).resolve().parent;DATA=ROOT/'hourly_trace';DATA.mkdir(exist_ok=True)

def chain(p,rho):return np.array([[1-p*(1-rho),p*(1-rho)],[1-p-(1-p)*rho,p+(1-p)*rho]])

def catalog(frame,start,K,W,slack=1,overhead=0.,rate_factor=1.,permission='LP',remote=True):
    f=frame[(frame.t>=start)&(frame.t<start+K)&frame.job_type_public.isin(['training','offline_inference'])&(frame.used_gpu_hours>0)].copy()
    if permission=='LP':f=f[f.priority_class=='LP']
    sums=f.groupby('t').used_gpu_hours.sum().reindex(range(start,start+K),fill_value=0)
    rmax=min(1.,float(sums.min()/W))
    jobs=[];rates=f.groupby('pod_id').gpu_request.min()*rate_factor/W
    for q in f.itertuples():
        t=int(q.t-start);D=(2 if q.job_type_public=='training' else 1)+slack
        jobs.append(dict(pod=q.pod_id,cls=q.job_type_public,origin=t,release=t+1,deadline=t+D,
                    w0=0.,beta=float(q.used_gpu_hours/sums[q.t])*(1+overhead if q.job_type_public=='training' else 1),
                    rate=float(rates[q.pod_id]),channels=[0,1] if remote or q.job_type_public!='training' else [0]))
    return jobs,rmax

