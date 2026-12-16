"""Refine particle radial resolution and sampling of the two crossing events."""
from concurrent.futures import ProcessPoolExecutor
from matched_radius_states import OUT, VARIABLES, MU, solve_protocol, crossing, np, pd


def traces(rate, sign, pulse_s=None):
    radius = "Positive particle sizes [m]"
    c = VARIABLES["c"]
    v = "Voltage [V]"
    sol, duration = solve_protocol(sign, rate=rate, soc=.6, mesh=(15,64,36),
                                   pulse_s=pulse_s, period_s=.5, outputs=[radius,c,v])
    rest = sol.cycles[1]
    r = rest[radius].entries[:,0,0]/MU
    keep = (r>=.7)&(r<1.3)
    t = rest.t-duration
    np.testing.assert_allclose(t, np.arange(7201)/2, atol=1e-7, rtol=0)
    return r[keep], rest[c].entries[keep], rest[v].entries


def analyze(rate):
    r,a,va = traces(rate,1)
    rb,b,vb = traces(rate,-1)
    np.testing.assert_array_equal(r,rb)
    base = pd.read_csv(OUT/"radius_pulse.csv").query("rate_C == @rate").sort_values("radius_over_mean")
    np.testing.assert_allclose(r,base.radius_over_mean)
    rows = []
    for stride in (1,2):
        t = np.arange(7201)[::stride]/2
        tv,n = crossing(t,(va-vb)[::stride])
        assert n==1
        for rad,g,prior in zip(r,a-b,base.lag_s,strict=True):
            tc,n = crossing(t,-g[::stride])
            assert n==1
            rows.append([rate,rad,stride/2,tv,tc,tc-tv,prior,tc-tv-prior])
    return rows


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=[row for case in pool.map(analyze,[.5,1,1.5]) for row in case]
    df=pd.DataFrame(rows,columns="rate_C radius_over_mean sample_s voltage_cross_s concentration_cross_s lag_s prior_lag_s shift_s".split())
    df.to_csv(OUT/"lag_refinement.csv",index=False)
    fine=df.query("sample_s==0.5")
    print(fine.groupby("rate_C")[["lag_s","shift_s"]].agg(["min","max"]))
    print("Maximum sampling effect (s)",abs(df.pivot(index=["rate_C","radius_over_mean"],columns="sample_s",values="lag_s").diff(axis=1)[1.0]).max())
    print("Matched-radius rate increments (s)",fine.pivot(index="radius_over_mean",columns="rate_C",values="lag_s").diff(axis=1).agg(["min","max"]))
