import json,pathlib
base=pathlib.Path('outputs')
nb=json.loads((base/'NMC811_Colab.ipynb').read_text(encoding='utf8'))
c=nb['cells']
def code(s):
 compile(s,'cell','exec')
 return dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True))
def md(s):return dict(cell_type='markdown',metadata={},source=s.splitlines(True))
sim=''.join(c[3]['source']).replace('1800','3600').replace('1801','3601')
test="""def crossing(t,g):
    idx=np.flatnonzero((g[:-1]>0)&(g[1:]<=0))
    if not len(idx):
        return np.nan,0
    i=idx[-1]
    return float(t[i]+(t[i+1]-t[i])*g[i]/(g[i]-g[i+1])),len(idx)

assert crossing(np.arange(1,4),np.array([2.,1.,-1.]))==(2.5,1)
assert np.isnan(crossing(np.arange(1,4),np.array([2.,1.,0.1]))[0])
"""
exec('import numpy as np\n'+test)
run="""import gc, csv, zipfile
from pathlib import Path
folder=Path('grid_check')
folder.mkdir(exist_ok=True)
grids=[(10,12,24),(15,18,36),(20,24,48)]
rows=[]
for d in (0.5,1.0,2.0):
    times=[]
    for mesh in grids:
        print(f'Pair {len(rows)+1}/9   D={d}   grid={mesh}',flush=True)
        a=simulate(1,rate=1,soc=.6,mesh=mesh,d_factor=d)
        gc.collect()
        b=simulate(-1,rate=1,soc=.6,mesh=mesh,d_factor=d)
        gc.collect()
        assert np.allclose(a[2][:2],b[2][:2],rtol=1e-4)
        t=a[-2]
        assert np.array_equal(t,b[-2]) and t[-1]==3600
        g=1000*(a[-1]-b[-1])
        tc,count=crossing(t,g)
        times.append(tc)
        path=folder/f'D{d}_grid{mesh[0]}.csv'
        np.savetxt(path,np.c_[t,a[-1],b[-1],g],delimiter=',',header='rest_s,A_V,B_V,A_minus_B_mV',comments='')
        change=abs(tc-times[-2]) if len(times)>1 else np.nan
        rows.append([pybamm.__version__,d,*mesh,tc,count,g[1799],g[-1],change])
        with open(folder/'summary.csv','w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['pybamm','D_factor','nx','nr','nsize','last_downcross_s','downcross_count','gap_1800s_mV','gap_3600s_mV','change_from_previous_grid_s'])
            w.writerows(rows)
        with zipfile.ZipFile('grid_check.zip','w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(folder.glob('*.csv')):
                z.write(p,p.name)
        print(f'Last crossing {tc:.2f} s, count {count}, grid change {change:.2f} s')
    if np.isfinite(times).all():
        print('Successive changes in seconds',abs(np.diff(times)))
print('Finished all 9 pairs.')
"""
nb['cells']=[md("""# NMC811 • Is the voltage crossover stable?
Run all cells in a fresh Colab session using Python 3.13 and PyBaMM 26.4.4 to match the previous sweep. Use a CPU. The final cell downloads grid_check.zip. The ZIP is updated after each completed pair in the runtime.
 
The 1C discharge starts at 60% charge and lasts 360 seconds. The rest lasts 3600 seconds. At each diffusivity, compare three grids for the same pair of cathodes. The primary measurement is the last positive-to-negative crossing of the raw voltage difference A minus B, interpolated between adjacent seconds. A missing crossing gives NaN. Check the count for multiple crossings and inspect the curves before interpreting any changes near zero.
 
Compare the changes between successive grids. If the last change is comparable to or larger than the earlier fit error of 1.32 seconds, the claimed timing precision needs further testing. The first grid has no previous grid for comparison. This is a numerical check only."""),
c[1],code(sim),code(test),code(run),code("from google.colab import files\nfiles.download('grid_check.zip')")]
(base/'NMC811_grid_check.ipynb').write_text(json.dumps(nb,indent=1),encoding='utf8')
