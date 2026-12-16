import numpy as np,zipfile,csv,sys
from pathlib import Path
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
z=zipfile.ZipFile(sys.argv[1] if len(sys.argv)>1 else Path.home()/'Downloads/diffusivity_results.zip')
assert z.testzip() is None
def read(name):return np.loadtxt(z.open(name+'.csv'),delimiter=',',skiprows=1)
def crossing(y,b=1):
 i=np.where((y[:-1]>0)&(y[1:]<=0))[0]
 i=i[i>=b-1]
 if not len(i):return np.nan
 j=i[-1]
 return j+1+y[j]/(y[j]-y[j+1])
s=read('diffusivity_study')
x=s[:,0]
assert np.allclose(x,np.arange(5,21)/10) and np.allclose(s[:,1]/4e-15,x)
B=[1,10,30,60]
T=[]
for row in s:
 a=read('diffusion_%.2f'%row[0])
 assert a.shape==(1800,6) and np.isfinite(a).all() and np.all(a[:,0]==np.arange(1,1801))
 raw=1000*(a[:,1]-a[:,2])
 g=raw-raw[0]
 assert np.allclose(a[:,3:5],1000*(a[:,1:3]-a[0,1:3]),atol=1e-9,rtol=0) and np.allclose(g,a[:,5],atol=1e-9,rtol=0)
 t=[crossing(raw)]+[crossing(raw-raw[b-1],b) for b in B]
 assert np.allclose(row[2:],[t[1],t[0],g[599],g[-1],max(abs(raw))],equal_nan=True,atol=1e-7,rtol=0)
 T.append(t)
 if row[0]==.5:print('end',raw[-1])
T=np.array(T)
names=['voltage']+['recovery_'+str(b)+'s' for b in B]
np.savetxt('times.csv',np.c_[x,s[:,1],T],delimiter=',',header='factor,D_m2_s,'+','.join(n+'_cross_s' for n in names),comments='',fmt='%.10g')
models={'Inverse':lambda x,a:a/x,'Power':lambda x,a,b:a*x**(-b),'Offset inverse':lambda x,a,c:a/x+c}
def fit(fn,u,v):return curve_fit(fn,u,v,p0=[500] if fn==models['Inverse'] else [500,1])[0]
stats=[];res=[]
fig,ax=plt.subplots(3,2,figsize=(10,9),height_ratios=[2,1,1.35])
colors=['#a84c17','#1164ad','#008271']
for j,y in enumerate(T.T):
 mask=np.isfinite(y)
 u,v=x[mask],y[mask]
 print(names[j],len(v),np.all(np.diff(v)<0),u[-1],v[-1])
 if j<2:
  ax[0,j].scatter(u,v/60,s=22,c='#16243b',zorder=5)
  ax[0,j].set_title(['Cell voltage','Recovery from 1 second'][j],weight='bold')
  ax[1,j].axhline(0,color='#888',lw=.7)
 for m,(key,fn) in enumerate(models.items()):
  p=fit(fn,u,v);e=v-fn(u,*p)
  cv=np.array([v[i]-fn(u[i],*fit(fn,np.delete(u,i),np.delete(v,i))) for i in range(len(u))])
  stats.append([names[j],key,len(v),p[0],p[1] if m else '',1-e@e/np.sum((v-v.mean())**2),np.mean(e**2)**.5,np.mean(cv**2)**.5])
  if j<2:
   print(stats[-1])
   q=np.linspace(u.min(),u.max(),180)
   ax[0,j].plot(q,fn(q,*p)/60,color=colors[m],label=key)
   ax[1,j].plot(u,e,'.-',color=colors[m])
  for xi,yi,ei,ci in zip(u,v,e,cv):res.append([names[j],key,xi,yi,yi-ei,ei,ci])
 if j:
  ax[2,0].plot(u,v/60,'.-',label=str(B[j-1])+' s')
  ax[2,1].plot(u,v-T[mask,1],'.-')
for file,header,rows in [('fits','metric,model,n,a,b_or_c,R2,RMSE_s,leave_one_out_RMSE_s',stats),('residuals','metric,model,factor,observed_s,fitted_s,residual_s,leave_one_out_residual_s',res)]:
 with open(file+'.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(header.split(','));w.writerows(rows)
for a in ax.flat:
 a.spines[['top','right']].set_visible(False);a.grid(alpha=.16);a.set_xticks([.5,.75,1,1.25,1.5,1.75,2]);a.tick_params(labelsize=8)
ax[0,0].set_ylabel('Crossover (min)')
ax[1,0].set_ylabel('Residual (s)')
ax[2,0].set_ylabel('Crossover (min)')
ax[2,0].set_title('Recovery by baseline',weight='bold')
ax[2,1].set_title('Shift from 1-second baseline (s)',weight='bold')
ax[2,0].legend(frameon=False,ncol=2,fontsize=8)
for a in ax[2]:a.set_xlabel('Diffusivity multiplier')
fig.legend(*ax[0,0].get_legend_handles_labels(),ncol=3,loc='upper center',bbox_to_anchor=(.5,.951),frameon=False)
fig.suptitle('NMC811 crossover times at 1C and 60% starting charge',weight='bold',fontsize=15)
fig.subplots_adjust(top=.87,bottom=.12,hspace=.47,wspace=.23)
fig.text(.065,.035,'Dots represent simulations. Residual = simulated time minus fitted time. Fits omit unobserved crossings.\nCrossing = last positive-to-negative change in A minus B during 30 minutes of rest. Each recovery starts at its indicated baseline.',fontsize=9)
for ext in ['png','pdf']:fig.savefig('fits.'+ext,dpi=140)

