import numpy as np
from pathlib import Path
exec(Path("core.py").read_text().split("def simulate")[0].split("def mix")[1].join(["def mix",""]))
t,a,b,_,_,gap = np.loadtxt('pilot.csv',delimiter=',',skiprows=1).T
assert len(t)==1800 and abs(gap[599]+1.35695744)<1e-7
assert np.allclose(gap,1000*((a-a[0])-(b-b[0])))
x = 0.1+(np.arange(48)+0.5)*1.8/48
r = x*5.22
wa,wb = (mix(x,s)/mix(x,s).sum() for s in (1,-1))
print(r@wa,r@wb)
pilot = r,wa,wb,t,a,b,gap
exec(Path("chart.py").read_text(encoding="utf8"))
