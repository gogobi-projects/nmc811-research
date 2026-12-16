import json,pathlib,csv,os,zipfile,tempfile
import numpy as np
base=pathlib.Path('outputs')
nb=json.loads((base/'NMC811_radial.ipynb').read_text(encoding='utf8'))
c=nb['cells']
def code(s):
 compile(s,'cell','exec')
 return dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True))
def md(s):return dict(cell_type='markdown',metadata={},source=s.splitlines(True))
prior={int(10*float(r['D_factor'])):float(r['t_cross_s']) for r in csv.DictReader((base/'radial_audit.csv').open()) if r['nr']=='48'}
assert len(prior)==3
settings="""# Default: finish the sweep at 1C and 60% starting charge.
# For a later separate batch change RATE to 0.5, 1, or 1.5 and SOC to 0.4, 0.6, or 0.8.
RATE, SOC = 1, 0.6
# Set True only to load a ZIP saved by this notebook for the same conditions.
RESTORE = False
"""
run='prior='+repr(prior)+'\n'+"""import gc, csv, io, zipfile
from pathlib import Path
assert RATE in (0.5,1,1.5) and SOC in (.4,.6,.8)
prefix=f'sweep48_{RATE:g}C_{round(100*SOC)}pct'
out=Path(prefix)
out.mkdir(exist_ok=True)
archive=Path(prefix+'.zip')
known=prior if RATE==1 and SOC==.6 else {}
todo=[i for i in range(5,21) if i not in known]
def filename(i):
    return f'{prefix}_D{i/10:.1f}.csv'
def check(data):
    assert data.shape==(3600,4) and np.isfinite(data).all()
    t,a,b,g=data.T
    assert np.array_equal(t,np.arange(1,3601))
    np.testing.assert_allclose(g,1000*(a-b),atol=1e-8,rtol=0)
    return crossing(t,g)
def read_trace(blob):
    return check(np.loadtxt(io.BytesIO(blob),delimiter=',',skiprows=1))
if RESTORE:
    from google.colab import files
    print('Select the previously saved '+archive.name)
    uploaded=files.upload()
    blob,=uploaded.values()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=[filename(i) for i in todo if filename(i) in z.namelist()]
        if not names:raise ValueError('No matching sweep data for these conditions.')
        for name in names:
            payload=z.read(name)
            read_trace(payload)
            (out/name).write_bytes(payload)
results={i:(tc,1,'prior radial_results.zip') for i,tc in known.items()}
def save():
    with open(out/'summary.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['rate_C','initial_soc','D_factor','radial_points','crossover_s','crossing_count','source','pybamm'])
        for i,(tc,count,source) in sorted(results.items()):
            w.writerow([RATE,SOC,i/10,48,tc,count,source,pybamm.__version__])
    tmp=archive.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(out/'summary.csv','summary.csv')
        for i in results:
            if i not in known:z.write(out/filename(i),filename(i))
    tmp.replace(archive)
for number,i in enumerate(todo,1):
    path=out/filename(i)
    print(f'Pair {number} of {len(todo)} at {i/10:.1f}x',flush=True)
    if path.exists():
        tc,count=read_trace(path.read_bytes())
    else:
        kwargs=dict(rate=RATE,soc=SOC,mesh=(15,48,36),d_factor=i/10,tight=False)
        a=simulate(1,**kwargs)
        gc.collect()
        b=simulate(-1,**kwargs)
        gc.collect()
        assert np.allclose(a[2][:2],b[2][:2],rtol=1e-4) and np.array_equal(a[-2],b[-2])
        data=np.c_[a[-2],a[-1],b[-1],1000*(a[-1]-b[-1])]
        tc,count=check(data)
        tmp=path.with_suffix('.tmp')
        np.savetxt(tmp,data,delimiter=',',header='rest_s,A_V,B_V,A_minus_B_mV',comments='')
        tmp.replace(path)
    results[i]=(tc,count,path.name)
    save()
    print(f'Crossing {tc:.2f} s, count {count}. Saved {archive.name}',flush=True)
print('Summary rows:',len(results))
"""
fit="""# Compare all models on the same crossings. Skip automatic fits if any crossing is missing or ambiguous.
from scipy.optimize import curve_fit
if len(results)==16 and all(row[1]==1 and np.isfinite(row[0]) for row in results.values()):
    x=np.arange(5,21)/10
    y=np.array([results[i][0] for i in range(5,21)])
    print('Times decrease throughout sweep:',bool((np.diff(y)<0).all()))
    for name,fn,guess in [('inverse',lambda x,a:a/x,[800]),('power',lambda x,a,b:a*x**(-b),[800,1]),('offset inverse',lambda x,a,b:a/x+b,[970,-140])]:
        p=curve_fit(fn,x,y,p0=guess)[0]
        e=y-fn(x,*p)
        cv=[]
        for i in range(len(x)):
            p_cv=curve_fit(fn,np.delete(x,i),np.delete(y,i),p0=guess)[0]
            cv.append(y[i]-fn(x[i],*p_cv))
        print(name,'coefficients',np.round(p,5),'RMSE (s)',round(np.sqrt(np.mean(e**2)),3),'leave-one-out RMSE (s)',round(np.sqrt(np.mean(np.square(cv))),3))
else:
    print('Review these cases before fitting:',[i/10 for i,v in results.items() if v[1]!=1 or not np.isfinite(v[0])])
"""
nb['cells']=[md("""# NMC811 • Refit crossover time at 48 radial divisions
Open in a fresh Colab CPU runtime. Run all cells. The default batch reuses the three verified 48-division times from radial_results.zip and runs 13 new pairs. Keep the earlier ZIP for those three raw traces. The new ZIP contains the 16-row summary and the 13 new traces. No file upload is needed for a fresh run.
 
The model uses PyBaMM 26.4.4, grid (15, 48, 36), 1C discharge for 360 s from 60% charge, then 3600 s of rest. Only positive particle diffusivity varies between conditions. The two particle distributions use the same settings as the earlier study. The primary outcome is the last downward crossing of the raw voltage difference A minus B, interpolated between one-second samples. A missing crossing stays missing.
 
**Saving progress.** After each pair the Files panel contains an updated ZIP. Download a copy periodically. If the session stops, set RESTORE to True in a new session and select your latest matching ZIP when prompted. The runtime alone cannot preserve a file after disconnection. If you still have the same runtime, rerunning the batch cell reuses completed pairs. Use a fresh session after changing the model.
 
**Later batches.** Only after checking the reference fit, change RATE or SOC for a separate batch. Each new condition needs 16 pairs. Duration changes with rate to keep nominal discharged charge fixed. These comparisons therefore vary both duration and current. The original 18-division equation and these 48-division runs must be reported separately. Leave-one-out error measures interpolation within this simulation design and cannot establish accuracy on real cells."""),
 c[1],c[2],c[3],code(settings),code(run),code(fit),code("from google.colab import files\nfiles.download(str(archive))")]
(base/'NMC811_sweep48.ipynb').write_text(json.dumps(nb,indent=1),encoding='utf8')
class Stub: __version__='test'
def dummy(sign,**kw):
 t=np.arange(1,3601)
 return None,None,[5.22,1.45,0],t,3.5+sign*(955/kw['d_factor']-139-t)*1e-6
ns={'np':np,'simulate':dummy,'pybamm':Stub}
exec(''.join(c[3]['source']),ns)
prev=os.getcwd()
with tempfile.TemporaryDirectory(dir='work') as tmp:
 os.chdir(tmp)
 try:
  exec(settings,ns)
  exec(run,ns)
  exec(fit,ns)
  with zipfile.ZipFile(ns['archive']) as z:
   assert len(z.namelist())==14 and z.testzip() is None
   assert len(list(csv.DictReader(z.read('summary.csv').decode().splitlines())))==16
  ns['simulate']=None
  exec(run,ns)
  assert len(ns['results'])==16
 finally:os.chdir(prev)
print('Dry run passed')
