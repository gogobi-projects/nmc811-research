import json, pathlib, csv,zipfile, tempfile,os
import numpy as np
base=pathlib.Path('outputs')
nb=json.loads((base/'NMC811_grid_check.ipynb').read_text(encoding='utf8'))
c=nb['cells']
def code(s):
 compile(s,'cell','exec')
 return dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True))
def md(s):return dict(cell_type='markdown',metadata={},source=s.splitlines(True))
sim=''.join(c[2]['source']).replace('d_factor=1.0):','d_factor=1.0, tight=False):').replace('rtol=1e-7, atol=1e-8','rtol=1e-8 if tight else 1e-7, atol=1e-9 if tight else 1e-8')
assert 'if tight' in sim
ref={}
with zipfile.ZipFile(pathlib.Path.home()/'Downloads/grid_check.zip') as z:
 for row in csv.DictReader(z.read('summary.csv').decode().splitlines()):
  if row['nx']=='15':ref[float(row['D_factor'])]=float(row['last_downcross_s'])
setup="""import sys, os, subprocess
os.environ['PYBAMM_DISABLE_TELEMETRY']='true'
os.environ['OMP_NUM_THREADS']='1'
subprocess.check_call([sys.executable, '-m','pip','install','-q','pybamm==26.4.4'])
import pybamm
assert pybamm.__version__=='26.4.4', 'Restart the runtime, then run again.'
print(sys.version,pybamm.__version__)
"""
run='reference='+repr(ref)+'\n'+"""import gc, csv, zipfile, sys
from pathlib import Path
out=Path('grid_sources')
out.mkdir(exist_ok=True)
# Points across cell regions, within each particle, and across particle sizes.
tests = {'through_cell':(20,18,36), 'radial':(15,24,36),
         'size_bins':(15,18,48), 'tighter_solver':(15,18,36)}
rows=[]
for d in (0.5,1.,2.):
    for label,mesh in tests.items():
        tight = label=='tighter_solver'
        print(f'Pair {len(rows)+1}/12, D factor {d}, {label}',flush=True)
        kw=dict(rate=1,soc=.6,mesh=mesh,d_factor=d,tight=tight)
        a=simulate(+1,**kw)
        gc.collect()
        b=simulate(-1,**kw)
        gc.collect()
        assert np.allclose(a[2][:2],b[2][:2],rtol=1e-4)
        t=a[-2]
        assert np.array_equal(t,b[-2]) and t[-1]==3600
        gap=1000*(a[-1]-b[-1])
        tc,count=crossing(t,gap)
        shift=tc-reference[d]
        name=f'{label}_{d}.csv'
        np.savetxt(out/name,np.c_[t,a[-1],b[-1],gap],delimiter=',',header='rest_s,A_V,B_V,A_minus_B_mV',comments='')
        rows.append([name,sys.version.split()[0],pybamm.__version__,d,label,*mesh,
                     1e-8 if tight else 1e-7,1e-9 if tight else 1e-8,reference[d],tc,count,shift])
        with open(out/'summary.csv','w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['file','python','pybamm','D_factor','test','nx','nr','nsize','rtol','atol','reference_s','last_downcross_s','count','shift_s'])
            w.writerows(rows)
        with zipfile.ZipFile('grid_sources.zip','w',zipfile.ZIP_DEFLATED) as z:
            for fn in ['summary.csv']+[r[0] for r in rows]:
                z.write(out/fn,fn)
        print(f'Crossing {tc:.2f} s, change from medium {shift:+.2f} s, count {count}')
print('Finished all 12 pairs.')
"""
nb['cells']=[md("""# Which setting changes the voltage crossover time?
Run all cells in a fresh Colab CPU session. The notebook uses PyBaMM 26.4.4. It reuses three medium-grid times from your grid_check.zip as references. A copy of grid_sources.zip is rebuilt after each completed pair in Colab's Files panel. The last cell downloads it.
 
Each test starts from the same medium grid (15, 18, 36) and changes one setting. The first three tests refine the mesh across cell regions, within the particle radius, or across the particle size distribution separately. The fourth keeps the medium grid and tightens both solver tolerances by a factor of ten. All use 1C, 60% initial charge, a 360 s discharge and 3600 s of rest.
 
A negative shift means the crossover happened earlier. Compare the magnitudes at each diffusivity. The largest shift suggests where to focus refinement. These changes need not add up to the joint grid shift. This diagnostic cannot establish the exact solution or validate a physical cell. Check the crossing count before interpreting timing differences."""),
 code(setup),code(sim),c[3],code(run),code("from google.colab import files\nfiles.download('grid_sources.zip')")]
(base/'NMC811_grid_sources.ipynb').write_text(json.dumps(nb,indent=1),encoding='utf8')
class Stub: __version__='test'
def dummy(sign,**kw):
 t=np.arange(1,3601)
 return None,None,[5.22,1.45,0],t,3.5+sign*(1234.5-t)*1e-6
ns={'np':np,'simulate':dummy,'pybamm':Stub}
exec(''.join(c[3]['source']),ns)
prev=os.getcwd()
with tempfile.TemporaryDirectory(dir='work') as tmp:
 os.chdir(tmp)
 try:
  exec(run,ns)
  with zipfile.ZipFile('grid_sources.zip') as z:
   assert len(z.namelist())==13 and z.testzip() is None
   assert all(abs(float(r['last_downcross_s'])-1234.5)<1e-6 for r in csv.DictReader(z.read('summary.csv').decode().splitlines()))
 finally:os.chdir(prev)
print('Dry run passed')
