import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

def show_pilot(result):
    r, wa, wb, t, a, b, gap = result
    fig, axes = plt.subplots(1,2,figsize=(11,4.5))
    fig.subplots_adjust(left=.085, right=.97, bottom=.22, top=.73, wspace=.32)
    ink, blue, orange = "#152E44","#086C81","#BE4E21"
    fig.text(.04,.91,"Cathode particle sizes and voltage recovery",size=17,color=ink,weight="bold")
    fig.text(.04,.835,"Simulated NMC811 cell   /   80% starting charge   /   1C discharge for 6 min   /   30 min rest",size=10,color=ink)
    ax, bx = axes
    for x in axes:
        x.spines[["top","right"]].set_visible(False)
        x.grid(axis="y",color="#d8e3eb",lw=.75)
        x.set_axisbelow(True)
        x.tick_params(colors=ink,labelsize=9)
        x.yaxis.set_major_locator(MaxNLocator(5))
    for weights,c,label in [(wa,blue,"A"),(wb,orange,"B")]:
        ax.plot(r,100*weights,"o-",ms=3,lw=1.9,color=c,label=label)
    ax.legend(frameon=False,loc="upper right")
    ax.set(xlabel="Particle radius (µm)",ylabel="Surface area per size bin (%)",ylim=(0,None))
    bx.axhline(0,color=ink,lw=.75)
    bx.plot(t/60,gap,color=blue,lw=2)
    bx.scatter([10],[gap[599]],color=orange,zorder=5)
    bx.annotate(f"{gap[599]:+.3f} mV at 10 min",(10,gap[599]),xytext=(8,14 if gap[599]<0 else -21),
                textcoords="offset points",color=orange,fontsize=10,weight="bold")
    bx.set(xlabel="Time after discharge (min)",ylabel="Recovery in A minus B (mV)",xlim=(0,30))
    fig.text(.04,.045,"Recovery is the voltage change since 1 second into rest. Both mixtures are hypothetical.",color=ink,size=9)
    fig.savefig("pilot.png",dpi=170,facecolor="white")
    plt.show()

show_pilot(pilot)
