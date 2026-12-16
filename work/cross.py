import numpy as np, matplotlib.pyplot as plt, zipfile,csv
from pathlib import Path
z=zipfile.ZipFile(Path.home()/'Downloads/research_results.zip')
fig,axes=plt.subplots(1,2,figsize=(10,4.5),sharey=True)
fig.subplots_adjust(left=.08,right=.98,bottom=.21,top=.73,wspace=.12)
def cross(x):
 i=np.flatnonzero((x[:-1]>0)&(x[1:]<=0))
 if not len(i):return ''
 j=i[-1]
 return round(j+1+x[j]/(x[j]-x[j+1]),1)
with open('outputs/crossings.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['C','initial_SOC','D_factor','baseline_s','recovery_gap_600_mV','recovery_gap_1800_mV','last_downcross_s','raw_gap_600_mV','raw_gap_1800_mV','raw_last_downcross_s'])
 for r,s,d,*_ in list(csv.reader(z.read('matrix.csv').decode().splitlines()))[1:]:
  a=np.loadtxt(z.open(f'rest_{r}C_{s}SOC_{d}D.csv'),delimiter=',',skiprows=1)
  raw=1000*(a[:,1]-a[:,2])
  for b in [1,10,30,60]:
   g=raw-raw[b-1]
   row=[r,s,d,b,g[599],g[-1],cross(g[b-1:]),raw[599],raw[-1],cross(raw)]
   if row[6]!='':row[6]=round(row[6]+b-1,1)
   w.writerow(row)
   if r=='1' and s=='0.6':
    print(row)
    if b==1:
     for ax,x in zip(axes,[g,raw]):
      color={'0.5':'#a83d17','1.0':'#2258a5','2.0':'#00816a'}[d]
      ax.plot(a[:,0]/60,x,label=d+'×',color=color,lw=2)
      if cross(x):ax.scatter(cross(x)/60,0,color=color,zorder=4)
for ax,title in zip(axes,['Difference in recovery from 1 second','Difference in cell voltage']):
 ax.set_title(title,fontsize=12)
 ax.axhline(0,color='#495765',lw=.8)
 ax.set(xlim=(0,30),xlabel='Rest time (minutes)')
 ax.spines[['top','right']].set_visible(False)
 ax.grid(alpha=.16)
axes[0].set_ylabel('A minus B (mV)')
fig.text(.05,.90,'Voltage recovery and cell voltage cross at different times',fontsize=16,weight='bold')
fig.text(.05,.81,'NMC811 simulation   /   1C discharge   /   60% initial charge',fontsize=10)
fig.legend(*axes[0].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.985,.91),ncol=3,frameon=False)
fig.text(.05,.035,'Colors show cathode diffusivity relative to the reference value. Dots mark the last positive-to-negative crossing.',fontsize=9)
fig.savefig('outputs/crossings.png',dpi=155)
