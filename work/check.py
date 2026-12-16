import numpy as np, matplotlib.pyplot as plt, csv, zipfile, itertools
from pathlib import Path
z=zipfile.ZipFile(Path.home()/'Downloads/research_results.zip')
assert z.testzip() is None
rows=list(csv.DictReader(z.read('matrix.csv').decode().splitlines()))
g={}
with open('outputs/checked.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['rate_C','initial_SOC','D_factor','gap_60s_mV','gap_600s_mV','gap_1800s_mV','gap_600s_from10s_mV','gap_1800s_from10s_mV','raw_A_minus_B_600s_mV','peak_abs_mV','peak_time_s'])
 for d in rows:
  r,s,k=list(d.values())[:3]
  a=np.loadtxt(z.open(f'rest_{r}C_{s}SOC_{k}D.csv'),delimiter=',',skiprows=1)
  assert d['status']=='ok' and a.shape==(1800,6) and np.isfinite(a).all() and np.array_equal(a[:,0],np.arange(1,1801))
  rec=1000*(a[:,1:3]-a[0,1:3])
  v=rec[:,0]-rec[:,1]
  assert np.allclose(a[:,3:],np.c_[rec,v],atol=1e-9,rtol=0)
  m=abs(v).argmax()
  assert np.allclose([*v[[59,599,1799]],abs(v[m])],list(map(float,list(d.values())[3:7])),atol=1e-9,rtol=0)
  w.writerow([r,s,k,*v[[59,599,1799]],v[599]-v[9],v[-1]-v[9],1000*(a[599,1]-a[599,2]),abs(v[m]),m+1])
  g[float(r),float(s),float(k)]=v
assert len(g)==len(rows)==27
for t in [599,1799]:
 for b in [0,9]:
  x={key:v[t]-v[b] for key,v in g.items()}
  print(t,b,sum(v>0 for v in x.values()),min(x.values()),max(x.values()),[k for k,v in x.items() if v*g[k][t]<0])
for k in [.5,1,2]:
 v=g[1,.6,k]
 print(k,v[599],v[599]-v[9],v[-1],np.where(np.diff(np.sign(v)))[0]+1)
print(max((abs(v).max(),k,abs(v).argmax()+1) for k,v in g.items()))
fig,ax=plt.subplots(1,3,figsize=(10,4.45))
fig.subplots_adjust(top=.73,bottom=.27,left=.09,right=.98,wspace=.23)
fig.text(.045,.90,'Voltage recovery after 10 minutes',fontsize=18,weight='bold',color='#17334a')
fig.text(.045,.825,'NMC811 simulations   /   A minus B in mV   /   Each panel uses a different cathode diffusivity',fontsize=11)
for i,k in enumerate([.5,1,2]):
 a=ax[i]
 data=np.array([[g[r,s,k][599] for r in [.5,1,1.5]] for s in [.8,.6,.4]])
 a.imshow(data,cmap='RdBu_r',vmin=-3.5,vmax=3.5,aspect='auto')
 for (y,x),n in np.ndenumerate(data):a.text(x,y,f'{n:+.2f}',ha='center',va='center',fontsize=12,color='white' if abs(n)>2 else '#132434')
 a.set_xticks(range(3),['0.5C','1C','1.5C'])
 a.set_yticks(range(3),['80%','60%','40%'] if not i else [])
 a.set_title(f'{k:g}× diffusivity',weight='bold')
 a.tick_params(length=0,pad=6)
 if not i:a.set_ylabel('Initial charge')
 if i==1:a.set_xlabel('Discharge rate')
 for sp in a.spines.values():sp.set_visible(False)
fig.text(.045,.047,'Blue means B recovered more. Red means A recovered more. Recovery starts 1 second into rest.',fontsize=10)
for ext in ['png','pdf']:fig.savefig('outputs/recovery.'+ext,dpi=180)
