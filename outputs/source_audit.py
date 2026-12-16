"""Run with the two ZIPs in Downloads, or supply their folder as the first argument."""
from pathlib import Path
import numpy as np, csv, zipfile, sys
import matplotlib.pyplot as plt
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Downloads'
z=zipfile.ZipFile(root/'grid_sources.zip')
ref=zipfile.ZipFile(root/'grid_check.zip')
assert z.testzip() is None and ref.testzip() is None
def trace(archive,name):
    a=np.loadtxt(archive.open(name),delimiter=',',skiprows=1)
    assert a.shape==(3600,4) and np.isfinite(a).all()
    t=a[:,0]
    assert np.array_equal(t,np.arange(1,3601))
    g=(a[:,1]-a[:,2])*1000
    np.testing.assert_allclose(a[:,3],g,atol=1e-9,rtol=0)
    i,=np.flatnonzero((g[:-1]>0)&(g[1:]<=0))
    assert np.all(g[:i+1]>0) and np.all(g[i+1:]<0)
    return t[i]+g[i]/(g[i]-g[i+1]),g
rows=list(csv.DictReader(z.read('summary.csv').decode().splitlines()))
dims={'through_cell':(20,18,36),'radial':(15,24,36),'size_bins':(15,18,48),'tighter_solver':(15,18,36)}
ds=[0.5,1.,2.]
assert len(rows)==12 and {r['file'] for r in rows}=={f'{nm}_{d}.csv' for nm in dims for d in ds}
results=[]; table=[]
for d in ds:
    med,mg=trace(ref,f'D{d}_grid15.csv')
    fine,fg=trace(ref,f'D{d}_grid20.csv')
    shifts=[]
    for nm,grid in dims.items():
        row,=[r for r in rows if float(r['D_factor'])==d and r['test']==nm]
        assert row['file']==f'{nm}_{d}.csv' and row['pybamm']=='26.4.4'
        assert tuple(int(row[k]) for k in ('nx','nr','nsize'))==grid
        assert (float(row['rtol']),float(row['atol']))==((1e-8,1e-9) if nm=='tighter_solver' else (1e-7,1e-8))
        t,g=trace(z,row['file'])
        np.testing.assert_allclose([med,t,t-med,1],[float(row[k]) for k in ['reference_s','last_downcross_s','shift_s','count']],rtol=0,atol=1e-8)
        shifts.append(t-med)
        results.append([d,nm,med,t,t-med,fine,t-fine,max(abs(g-mg)),max(abs(g-fg)),g[599]-g[0]])
        if nm=='radial':print('D, medium, radial, fine, radial - fine, max abs voltage gap difference vs fine (mV)',d,med,t,fine,t-fine,max(abs(g-fg)))
    table.append(shifts)
    print('shifts',shifts,'joint shift',fine-med)
with open('source_audit.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['D_factor','test','medium_s','test_s','test_minus_medium_s','fine_s','test_minus_fine_s','max_abs_gap_change_from_medium_mV','max_abs_gap_change_from_fine_mV','recovery_difference_600s_mV'])
    w.writerows(results)
fig,ax=plt.subplots(figsize=(10,4.9))
fig.subplots_adjust(left=.226,right=.95,top=.73,bottom=.23)
ink='#173447'
fig.text(.04,.90,'Which setting changes the voltage crossover time?',weight='bold',fontsize=17,color=ink)
fig.text(.04,.817,'NMC811 simulation   /   1C discharge   /   60% initial charge   /   Absolute change from the medium grid',color=ink,fontsize=10.5)
for i,(d,color) in enumerate(zip(ds,['#b14f24','#17669a','#008066'])):
    ax.scatter(np.abs(table[i]),np.array([2,3,1,0])+.19*(1-i),label=f'{d:g}×',color=color,s=48,zorder=5)
ax.set_xscale('log')
ax.set_xlim(.00008,30)
ax.set_ylim(-.55,3.52)
ax.set_yticks([3,2,1,0],['Particle radius grid','Through-cell grid','Particle size bins','Solver tolerances'])
ax.set_xticks([1e-4,.001,.01,.1,1,10],['0.0001','0.001','0.01','0.1','1','10'])
ax.grid(axis='x',alpha=.25)
ax.spines[['right','left','top']].set_visible(False)
ax.tick_params(axis='y',length=0,pad=12)
ax.set_xlabel('Absolute timing shift (seconds, log scale)')
ax.legend(loc='lower right',title='Cathode diffusivity',frameon=False,ncol=3,fontsize=9)
fig.text(.04,.04,'Times use linear interpolation between 1 s samples. Subsecond shifts describe numerical sensitivity only.',fontsize=9,color=ink)
for ext in ['png','pdf']:fig.savefig('source_effects.'+ext,dpi=155)

