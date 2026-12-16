import json, pathlib, csv,zipfile,tempfile,os
import numpy as np
base=pathlib.Path('outputs')
nb=json.loads((base/'NMC811_grid_sources.ipynb').read_text(encoding='utf8'))
c=nb['cells']
def code(s):
 compile(s,'cell','exec')
 return dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True))
def md(s):return dict(cell_type='markdown',metadata={},source=s.splitlines(True))
prior={}
for r in csv.DictReader((base/'source_audit.csv').open()):
 if r['test']=='radial':
  prior[float(r['D_factor'])]={18:float(r['medium_s']),24:float(r['test_s'])}
run='prior='+repr(prior)+'\n'+"""import gc, csv, zipfile, sys
from pathlib import Path
out=Path('radial_results')
out.mkdir(exist_ok=True)
rows=[]
def save():
    with open(out/'summary.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['D_factor','radial_points','crossover_s','previous_nr','signed_change_s','absolute_change_pct_previous','source','count','pybamm'])
        w.writerows(rows)
    with zipfile.ZipFile('radial_results.tmp','w',zipfile.ZIP_DEFLATED) as z:
        z.write(out/'summary.csv','summary.csv')
        for d,n,*rest in rows:
            if n>24:
                name=f'D{d}_nr{n}.csv'
                z.write(out/name,name)
    Path('radial_results.tmp').replace('radial_results.zip')

completed=0
for d in (0.5,1.0,2.0):
    previous=None
    for nr in (18,24,36,48):
        if nr<=24:
            tc,count=prior[d][nr],1
        else:
            print(f'Pair {completed+1}/6, D factor {d}, radial points {nr}',flush=True)
            kw=dict(rate=1,soc=.6,mesh=(15,nr,36),d_factor=d,tight=False)
            a=simulate(+1,**kw)
            gc.collect()
            b=simulate(-1,**kw)
            gc.collect()
            assert np.allclose(a[2][:2],b[2][:2],rtol=1e-4)
            t=a[-2]
            assert np.array_equal(t,b[-2]) and np.array_equal(t,np.arange(1,3601))
            gap=1000*(a[-1]-b[-1])
            assert np.isfinite(gap).all()
            tc,count=crossing(t,gap)
            name=f'D{d}_nr{nr}.csv'
            np.savetxt(out/name,np.c_[t,a[-1],b[-1],gap],delimiter=',',header='rest_s,A_V,B_V,A_minus_B_mV',comments='')
            completed+=1
        diff=tc-previous if previous is not None else np.nan
        pct=100*abs(diff)/previous if previous is not None else np.nan
        rows.append([d,nr,tc,prev_nr if previous is not None else '',diff,pct,'prior' if nr<=24 else 'new',count,pybamm.__version__])
        prev_nr,previous=nr,tc
        if nr>24:save()
        print(f'{d}× | {nr} points | {tc:.3f} s | shift {diff:+.3f} s | crossings {count}',flush=True)
print('Complete. Check for missing times or multiple crossings before interpreting shifts.')
"""
nb['cells']=[md("""# NMC811 • How much does finer radial spacing change crossover time?
Run all cells in a fresh CPU session on Colab. The final cell downloads radial_results.zip. Each new pair updates that ZIP in the Files panel. Save the ZIP before disconnecting. Use the same PyBaMM version as the earlier study.
 
The medium grid used 18 radial points. At 24 points, the three crossover times were within 0.034 s of those on a grid refined in all three dimensions. Both used the same radial resolution, so the comparison cannot tell us whether 24 points are sufficient.
 
The earlier times at 18 and 24 points are included below. Only 36 and 48 points are new. Both electrodes use the same radial resolution. Through-cell points stay at 15 per region and size bins at 36. Hold the initial charge at 60%, discharge at 1C for 360 seconds and observe an hour of rest.
 
Compare successive absolute timing shifts within each diffusivity. Check whether the direction of the diffusivity trend persists and whether the 36-to-48 shift is small compared with the timing precision you intend to report. A shift is a sensitivity check, not an absolute error bound. The solver records voltages every second. Subsecond crossover times come from linear interpolation."""),
 c[1],c[2],c[3],code(run),code("from google.colab import files\nfiles.download('radial_results.zip')")]
(base/'NMC811_radial.ipynb').write_text(json.dumps(nb,indent=1),encoding='utf8')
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
  with zipfile.ZipFile('radial_results.zip') as z:
   assert len(z.namelist())==7 and z.testzip() is None
   rows=list(csv.DictReader(z.read('summary.csv').decode().splitlines()))
   assert len(rows)==12 and sum(r['source']=='new' for r in rows)==6
   assert all(abs(float(r['crossover_s'])-1234.5)<1e-6 for r in rows if r['source']=='new')
 finally:os.chdir(prev)
print('Dry run passed')
