"""Run with radial_results.zip, grid_sources.zip and grid_check.zip in Downloads or pass the directory."""
from pathlib import Path
import numpy as np, sys, csv, zipfile
import matplotlib.pyplot as plt
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Downloads'
zs=[zipfile.ZipFile(p/(s+'.zip')) for s in ['radial_results','grid_sources','grid_check']]
assert all(z.testzip() is None for z in zs)
summary=list(csv.DictReader(zs[0].read('summary.csv').decode().splitlines()))
assert len(summary)==12
def check(z,filename):
    arr=np.loadtxt(z.open(filename),delimiter=',',skiprows=1)
    assert arr.shape==(3600,4) and np.isfinite(arr).all()
    t,a,b,g=arr.T
    np.testing.assert_array_equal(t,np.arange(1,3601))
    gap=1000*(a-b)
    np.testing.assert_allclose(gap,g,atol=1e-9,rtol=0)
    i,=np.where((gap[:-1]>0)&(gap[1:]<=0))[0]
    assert (gap[:i+1]>0).all() and (gap[i+1:]<0).all()
    return t[i]+gap[i]/(gap[i]-gap[i+1]),gap
ds=[.5,1.,2.]
nr=[18,24,36,48]
T=np.zeros((3,4)); output=[]
for j,d in enumerate(ds):
    for i,n in enumerate(nr):
        z,name={18:(zs[2],f'D{d}_grid15.csv'),24:(zs[1],f'radial_{d}.csv')}.get(n,(zs[0],f'D{d}_nr{n}.csv'))
        tc,g=check(z,name)
        row,=[r for r in summary if float(r['D_factor'])==d and int(r['radial_points'])==n]
        assert row['pybamm']=='26.4.4' and row['source']==('prior' if i<2 else 'new')
        assert row['previous_nr']==(str(nr[i-1]) if i else '')
        T[j,i]=tc
        change=tc-T[j,i-1] if i else np.nan
        pct=abs(change)*100/T[j,i-1] if i else np.nan
        np.testing.assert_allclose([tc,change,pct,1],[float(row[k]) for k in ('crossover_s','signed_change_s','absolute_change_pct_previous','count')],atol=1e-8,rtol=0,equal_nan=True)
        output.append([d,n,name,tc,change,pct,g[1799],g[599]-g[0],np.max(abs(g-prev)) if i else np.nan])
        prev=g
    print(d, T[j], 'change vs 18',tc-T[j,0], 'last shift', change, pct, 'max gap change',output[-1][-1])
with open('radial_audit.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['D_factor','nr','trace','t_cross_s','change_s','change_abs_percent_previous','raw_gap_at_1800s_mV','recovery_gap_600s_mV','max_gap_change_from_previous_mV'])
    w.writerows(output)
# Fit the endpoints of each grid independently and test at D/D0 = 1
with open('radial_model_check.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['nr','endpoint_a_s','endpoint_b_s','prediction_at_1x_s','observed_at_1x_s','predicted_minus_observed_s'])
    for n,(lo,mid,hi) in zip(nr,T.T):
        a=(lo-hi)/1.5; b=hi-a/2
        print(n,a,b,a+b,mid,a+b-mid)
        w.writerow([n,a,b,a+b,mid,a+b-mid])
print('old extrapolated to finer mesh',969.7460370390666/np.array(ds)-141.98679797394678-T[:,-1])
ink='#183047'
fig,axes=plt.subplots(1,3,figsize=(10.9,4.7))
fig.subplots_adjust(left=.075,right=.975,bottom=.25,top=.72,wspace=.33)
fig.text(.035,.9,'Finer radial grids predict earlier voltage crossovers',weight='bold',fontsize=17,color=ink)
fig.text(.035,.816,'NMC811 simulation   /   1C discharge   /   60% initial charge   /   60 minutes of rest',fontsize=11,color=ink)
for ax,d,y,col in zip(axes,ds,T,['#a94218','#145b99','#007264']):
    ax.plot(nr,y,'o-',color=col,linewidth=2,ms=6)
    ax.set_xticks(nr)
    ax.set_title(f'{d:g}× diffusivity',weight='bold',size=12)
    ax.set_ylim(y[-1]-np.ptp(y)*.23,y[0]+np.ptp(y)*.20)
    ax.grid(axis='y',alpha=.21)
    ax.spines[['top','right']].set_visible(False)
    ax.ticklabel_format(axis='y',style='plain',useOffset=False)
    ax.annotate(f'{y[-1]:.2f} s',(48,y[-1]),xytext=(-1,12),textcoords='offset points',ha='right',weight='bold',color=col)
    ax.set_xlabel('Radial divisions per particle')
axes[0].set_ylabel('Crossover time (s)')
fig.text(.035,.052,'Each panel uses a different vertical scale. The crossover occurs when cell A’s voltage falls below cell B’s during rest.',color=ink,size=9.5)
for ext in ['png','pdf']:fig.savefig('radial_study.'+ext,dpi=155)

