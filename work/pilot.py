from core import *
import csv

def compare(rate=1, soc=0.8, mesh=(10,12,24), d_factor=1.0):
    right, left = [simulate(s,rate,soc,mesh,d_factor) for s in (1,-1)]
    radius, weights_a, ma, t, a = right
    rb, weights_b, mb, tb, b = left
    assert np.allclose(radius,rb) and np.array_equal(t,tb)
    assert np.allclose(ma[:2],mb[:2],rtol=1e-4), (ma,mb)
    gap = 1000*((a-a[0])-(b-b[0]))
    print(f"rate={rate}C, start={soc:.0%}, mesh={mesh}, D factor={d_factor}")
    print("Mean radius (um), SD (um), skewness")
    print("A",np.round(ma,6),"B",np.round(mb,6))
    print("A minus B recovery (mV) at 60, 600 and 1800 s",gap[[59,599,1799]],flush=True)
    return radius,weights_a,weights_b,t,a,b,gap

pilot = compare()
def export(data, name):
    r,wa,wb,t,a,b,gap = data
    with open(name+".csv","w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["rest_s","A_V","B_V","A_recovery_mV","B_recovery_mV","A_minus_B_recovery_mV"])
        writer.writerows(zip(t,a,b,1000*(a-a[0]),1000*(b-b[0]),gap))
export(pilot,"pilot")
