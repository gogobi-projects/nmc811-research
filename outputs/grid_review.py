from pathlib import Path
import numpy as np, csv, zipfile, sys
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Downloads'
z=zipfile.ZipFile(root/'grid_check.zip')
sweep=zipfile.ZipFile(root/'diffusivity_results.zip')
old=zipfile.ZipFile(root/'research_results.zip')
def read(z,name):
    return np.loadtxt(z.open(name+'.csv'),delimiter=',',skiprows=1)
def cross(a):
    t=a[:,0]; g=1000*(a[:,1]-a[:,2])
    assert np.isfinite(a).all() and np.array_equal(t,np.arange(1,len(a)+1))
    ids=np.flatnonzero((g[:-1]>0)&(g[1:]<=0))
    if not len(ids):return np.nan
    assert len(ids)==1
    i=ids[-1]
    return t[i]+g[i]/(g[i]-g[i+1])
assert z.testzip() is None
summary=list(csv.DictReader(z.read('summary.csv').decode().splitlines()))
assert len(summary)==9 and all(r['pybamm']=='26.4.4' for r in summary)
ds=[.5,1.,2.]
grids=[(10,12,24),(15,18,36),(20,24,48)]
T=np.zeros((3,3)); traces={}
for j,d in enumerate(ds):
    for i,(n,r,s) in enumerate(grids):
        a=read(z,f'D{d}_grid{n}')
        assert a.shape==(3600,4)
        g=1000*(a[:,1]-a[:,2])
        assert np.allclose(g,a[:,3],atol=1e-9,rtol=0)
        t=T[j,i]=cross(a)
        assert np.isfinite(t) and np.sum(np.diff(np.sign(g))!=0)==1
        match,=[row for row in summary if float(row['D_factor'])==d and int(row['nx'])==n]
        vals=[float(match[k]) for k in list(match)[3:]]
        expected=[r,s,t,1,g[1799],g[-1],abs(t-T[j,i-1]) if i else np.nan]
        np.testing.assert_allclose(vals,expected,atol=1e-8,rtol=0,equal_nan=True)
        if j==0:traces[n]=a
        if i==1:
            prior=read(sweep,f'diffusion_{d:.2f}')
            print('Max change in overlapping A and B voltages (mV)',d,1000*abs(a[:1800,1:3]-prior[:,1:3]).max())
change=-np.diff(T,axis=1)
print(T,change,100*change[:,1]/T[:,1])
with open('grid_audit.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['D_factor','coarse_s','medium_s','fine_s','coarse_minus_medium_s','medium_minus_fine_s','shift_pct_of_medium'])
    for d,t,c in zip(ds,T,change):w.writerow([d,*t,*c,100*c[1]/t[1]])
x=np.arange(5,21)/10
y=np.array([cross(read(sweep,f'diffusion_{d:.2f}')) for d in x])
assert np.isnan(y[0]) and np.isfinite(y[1:]).all()
y[0]=T[0,1]
def offset(x,a,b):return a/x+b
def power(x,a,b):return a*x**(-b)
def inverse(x,a):return a/x
def fitted(fn,X,Y):return curve_fit(fn,X,Y,p0=[800] if fn==inverse else [800,1])[0]
with open('grid_refit.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['n','model','a_s','b_or_offset','RMSE_s','LOO_RMSE_s','R2'])
    for j in (1,0):
        u,v=x[j:],y[j:]
        for fn in (inverse,power,offset):
            p=fitted(fn,u,v);e=v-fn(u,*p)
            cv=[v[i]-fn(u[i],*fitted(fn,np.delete(u,i),np.delete(v,i))) for i in range(len(u))]
            row=[len(u),fn.__name__,p[0],p[1] if len(p)>1 else '',np.sqrt(np.mean(e**2)),np.sqrt(np.mean(np.square(cv))),1-e@e/np.sum((v-v.mean())**2)]
            w.writerow(row);print(*row)
            if j and fn==offset:print('old prediction',fn(.5,*p))
print('rate check')
for rate in ('0.5','1','1.5'):
    print(rate,cross(read(old,f'rest_{rate}C_0.6SOC_1.0D')))
fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.9),gridspec_kw={'width_ratios':[1.15,1]})
fig.subplots_adjust(left=.085,right=.975,top=.745,bottom=.235,wspace=.33)
ink='#162f45';blue='#2665a1';teal='#00796a';rust='#b85121'
fig.text(.04,.90,'Grid resolution shifts the predicted voltage crossover',weight='bold',fontsize=17,color=ink)
fig.text(.04,.82,'NMC811 simulation   /   1C discharge for 360 s   /   60% initial charge   /   60 min rest',fontsize=11,color=ink)
for (n,a),c,label in zip(traces.items(),[rust,blue,teal],['Coarse','Medium','Fine']):
    ax.plot(a[:,0],a[:,3],color=c,label=label,lw=2)
    ax.scatter(cross(a),0,s=34,c=c,zorder=5)
ax.axhline(0,color=ink,lw=.8)
ax.axvline(1800,color=ink,lw=1,ls='--')
ax.set(xlim=(1760,1870),ylim=(-.17,.21),xlabel='Seconds into rest',ylabel='Voltage A minus B (mV)')
ax.legend(loc='upper right',fontsize=9,frameon=False)
ax.set_title('At 0.5× diffusivity, near 30 minutes',loc='left',fontsize=12,weight='bold')
for i,v in enumerate(change[:,1]):
    bx.barh(i,v,color=teal,height=.54)
    bx.text(v+.24,i,f'{v:.2f} s',va='center',color=ink,weight='bold')
bx.set(yticks=[0,1,2],yticklabels=['0.5×','1×','2×'],xlabel='Earlier crossover on the fine grid (s)',xlim=(0,18))
bx.invert_yaxis()
bx.axvline(1.32186,color=rust,ls='--',lw=1.5)
bx.set_title('Medium to fine grid',loc='left',fontsize=12,weight='bold')
for a in (ax,bx):
    a.spines[['top','right']].set_visible(False);a.grid(alpha=.14);a.set_axisbelow(True)
fig.text(.04,.052,'Dashed lines mark the original 1,800 s observation limit (left) and the earlier 1.32 s fit RMSE (right).',fontsize=10,color=ink)
for ext in ['png','pdf']:fig.savefig('grid_review.'+ext,dpi=160)

