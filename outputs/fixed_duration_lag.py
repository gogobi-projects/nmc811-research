"""Compare three 360-second discharge protocols at the refined resolution."""
from concurrent.futures import ProcessPoolExecutor
from lag_refinement import OUT, traces, crossing, np, pd


def run(rate):
    radii, a, va = traces(rate, 1, pulse_s=360)
    rb, b, vb = traces(rate, -1, pulse_s=360)
    np.testing.assert_array_equal(radii, rb)
    t = np.arange(7201)/2
    tv, nv = crossing(t, va-vb)
    rows = []
    for r, dc in zip(radii, a-b, strict=True):
        tc, nc = crossing(t, -dc)
        rows.append((rate,r,tv,tc,tc-tv,nv,nc))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = [row for result in pool.map(run,[.5,1,1.5]) for row in result]
    df = pd.DataFrame(rows, columns="rate_C radius_over_mean voltage_cross_s concentration_cross_s lag_s voltage_downcross_count concentration_upcross_count".split())
    prior = pd.read_csv(OUT/"lag_refinement.csv").query("sample_s==0.5")
    for rate, group in df.groupby("rate_C"):
        prev = prior[prior.rate_C==rate]
        np.testing.assert_allclose(group.radius_over_mean, prev.radius_over_mean)
        if rate==1:
            np.testing.assert_allclose(group.lag_s,prev.lag_s,rtol=0,atol=.01)
    df["pulse_s"] = 360
    df["nominal_end_SOC_pct"] = 60-10*df.rate_C
    df.to_csv(OUT/"fixed_duration_lag.csv",index=False)
    print(df.groupby("rate_C")[["voltage_cross_s","lag_s","voltage_downcross_count","concentration_upcross_count"]].agg(["min","max"]).to_string())
    print(df.pivot(index="radius_over_mean",columns="rate_C",values="lag_s").diff(axis=1).agg(["min","max"]))
