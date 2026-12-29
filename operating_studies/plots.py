"""Vector outputs for all four displays."""
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np
p=Path(__file__).resolve().parent
d=p/'results'
navy='#163D60';teal='#00736F';rust='#AC420F';grey='#637488'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':grey,'axes.labelcolor':navy,'xtick.labelsize':9,'ytick.labelsize':9,'xtick.color':grey,'ytick.color':grey,'axes.titleweight':'bold','axes.titlesize':11,'text.color':'#182F48','axes.labelpad':5,'pdf.fonttype':42,'legend.fontsize':9})
def save(f,n):
    f.savefig(d/(n+'.pdf'),bbox_inches='tight',pad_inches=.06,metadata={'CreationDate':None,'Creator':'Matplotlib'})
    plt.close(f)
def grid(a):
    a.set_axisbelow(True);a.grid(axis='y',color='#dae5eb',lw=.8)
f,(a,b)=plt.subplots(2,1,figsize=(7.15,4.55),height_ratios=(1,2.65),gridspec_kw={'hspace':.70})
v=pd.read_csv(p/'events.csv',parse_dates=['date']).date
x=(v-v.min()).dt.days
a.set(title=None,xticks=[],yticks=[],xlim=(-1.5,39),ylim=(-.24,1.22))
a.set_title('A   Six planned calls, each lasting four hours',loc='left',pad=10)
a.spines['left'].set_visible(False);a.spines['bottom'].set_visible(False)
a.hlines(0,0,37,color=grey);a.vlines(x,0,.65,color=navy,lw=2);a.scatter(x,[.65]*6,s=24,c=navy)
for at,lab,align in [(0,'June 23–25','left'),(24,'July 17','center'),(37,'July 29–30','right')]:
    a.text(at,.94,lab,ha=align,va='bottom',fontsize=9)
a.text(13,.16,'22 days between starts',ha='center',fontsize=9,color=grey)
a.text(30,.16,'12 days',ha='center',fontsize=9,color=grey)
q=pd.read_csv(d/'calendar.csv')
b.set_title('B   Minimum guaranteed processing rate for a 1 MW offer',loc='left',pad=10)
for k,c,m,ls,y in [('Daily',rust,'^','--','Six successive days'),('Recorded',navy,'o','-','Recorded dates'),('Separated',teal,'s',':','Separated dates')]:
    w=q[(q.h==.1)&(q.restart==0)&(q.pattern==k)&(q.D>=20)]
    b.plot(w.D,1000*w.z,ls=ls,marker=m,c=c,label=y,ms=5,lw=1.7,mfc='white' if k!='Recorded' else c)
b.set(xticks=[20,24,30,36,40,48,60,72,96],ylim=(-5,109),xlabel='Time allowed after each call (hours)',ylabel='kW equivalent')
grid(b);b.legend(frameon=False,loc='upper right');b.axvline(36,color=grey,ls=':',lw=.8,zorder=0)
for y,yy,c in [(52.381,-21,navy),(11.111,5,teal)]:
    b.annotate(f'{y:.1f}',(36,y),xytext=(4,yy),textcoords='offset points',color=c,weight='bold',fontsize=9)
save(f,'dates')
f,axs=plt.subplots(1,2,figsize=(7.2,2.51),gridspec_kw={'wspace':.16})
for a,z in zip(axs,[0,.025]):
    a.set_title('A   No reserve' if not z else 'B   Reserve of 0.025 per slot',loc='left',pad=12)
    a.set(xlim=(.44,.86),ylim=(-.07,2.65),yticks=[],xlabel='Work given to A in slot 1',xticks=[.5,.6,.7,.8]);a.spines['left'].set_visible(False)
    for y,lo,hi,c,lab in [(1.81,.8-z,.8,rust,'Early shortage'),(.60,.50+z,.7+3*z,navy,'Late shortage')]:
        a.plot([lo,hi],[y,y],color=c,lw=4,solid_capstyle='round');a.scatter([lo,hi],[y,y],s=31,color=c)
        a.text(.458,y+.32,lab,color=c,va='bottom',fontsize=9.5)
        if hi-lo>.04:
            for v in [lo,hi]:a.text(v,y-.21,f'{v:g}',fontsize=8.5,ha='center',va='top',color=c)
    if z:
        a.vlines(.775,.61,1.8,lw=1.5,ls='--',color=teal)
        a.annotate('Only shared choice',xy=(.775,1.33),xytext=(.448,1.33),fontsize=8.6,va='center',color=teal,arrowprops=dict(arrowstyle='->',color=teal))
    else:
        a.text(.80,1.57,'0.8',ha='center',va='top',fontsize=8.7,color=rust)
        a.annotate('',xy=(.8,1.17),xytext=(.7,1.17),arrowprops=dict(arrowstyle='<->',color=grey))
        a.text(.68,1.2,'Gap 0.10',ha='right',color=grey,fontsize=9)
save(f,'notice')
v=pd.read_csv(d/'offers.csv')
f,(a,b)=plt.subplots(2,1,figsize=(7.15,5.15),sharex=True,gridspec_kw={'hspace':.62})
x=np.arange(44)
a.set_title('A   Maximum relief per call for a specified workload sequence',loc='left',pad=10)
for k,c,m in [(1,grey,'s'),(2,teal,'^'),(3,navy,'o')]:
    w=v[v.K==k].limit.to_numpy()
    for h in [0,22]:a.plot(x[h:h+22],w[h:h+22],color=c,marker=m,lw=1,ms=3.4)
    a.text(44.3,w.mean(),str(k)+' call'+('s' if k>1 else ''),color=c,fontsize=9,va='center')
a.set(ylabel='Work units',ylim=(.30,.614),yticks=[.34,.40,.46,.52,.58])
b.set_title('B   Three calls at a fixed offer of 0.34',loc='left',pad=10)
b.hlines([1/3,.34],-.5,43.5,linestyles=['--','-'],colors=[grey,navy],lw=.9)
for sel,m,c in [(w<.34,'v',rust),(w>=.34,'o',teal)]:
    b.vlines(x[sel],.34,w[sel],color=c,lw=1);b.scatter(x[sel],w[sel],marker=m,s=18,color=c)
for y,s in [(1/3,'1/3'),(.34,'0.34')]:b.text(44.3,y,s,va='center',fontsize=9)
b.set(ylim=(.332,.3506),ylabel='Work units',yticks=[.335,.34,.345,.350])
for ax in [a,b]:
    grid(ax);ax.set_xlim(-1,49.5);ax.axvline(21.5,ls=':',color=grey,lw=1);ax.spines['bottom'].set_bounds(0,43)
b.set_xticks([0,5,10,15,20,22,27,32,37,42],['00','05','10','15','20']*2)
for at,day in [(10.5,'Day 110'),(32.5,'Day 111')]:b.text(at,-.25,day,ha='center',va='top',transform=b.get_xaxis_transform())
save(f,'offers')
q=pd.read_csv(d/'comparisons.csv').query("design=='grid'").dropna(subset=['opt']).sort_values('edf_saving').reset_index(drop=True)
f,a=plt.subplots(figsize=(7.1,2.85));grid(a);x=q.index+1
a.vlines(x,q.edf_saving,q.least_saving,color='#aac1d3',lw=1.2,zorder=1)
a.scatter(x,q.least_saving,marker='s',s=22,color=navy,label='Minimum immediate cost',zorder=3)
a.scatter(x,q.edf_saving,marker='o',s=25,color=teal,label='Earliest deadline first',zorder=3)
i=q[q.label=='base'].index[0]+1;a.axvspan(i-.42,i+.42,color='#F3CC95',alpha=.52,zorder=-1)
a.annotate('Base case',(i,17),xytext=(i+2,22),fontsize=9,color=rust,arrowprops=dict(arrowstyle='->',color=rust))
a.set(xlabel='Feasible cases ordered by savings over earliest deadline first',ylabel='Cost saving (%)',ylim=(-2,50),xlim=(.1,29.9),xticks=[1,5,10,15,20,25,29])
a.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=2,frameon=False)
save(f,'first')
