from concurrent.futures import ProcessPoolExecutor
from matched_radius_states import extract, crossing, np, pd, OUT


def compare(factor, rate=1):
    a, va = extract(1, factor, rate)
    b, vb = extract(-1, factor, rate)
    pd.testing.assert_index_equal(a.index, b.index)
    delta = (a-b).reset_index()
    tc, count = crossing(np.arange(3601), va-vb)
    assert count == 1
    rows = []
    for radius, group in delta.groupby("radius_over_mean"):
        end = group[(group.step=="discharge") & (group.seconds_from_cutoff==0)].iloc[0]
        rest = group[group.step=="rest"]
        t = rest.seconds_from_cutoff.to_numpy()
        c = rest.c.to_numpy()
        np.testing.assert_allclose(c[0], end.c, atol=1e-5)
        up = np.flatnonzero((c[:-1]<0) & (c[1:]>=0))
        first = np.nan
        if len(up):
            i = up[0]
            first = t[i]+c[i]/(c[i]-c[i+1])
        rows.append([factor,radius,end.c,end.j,tc,np.interp(tc,t,c),first,first-tc,len(up)])
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = [row for result in pool.map(compare,[.5,1,2]) for row in result]
    df = pd.DataFrame(rows, columns="D_factor radius_over_mean end_delta_c_mol_m3 end_delta_j_A_m2 voltage_cross_s delta_c_at_cross_mol_m3 first_c_upcross_s lag_s n_upcross".split())
    df.to_csv(OUT/"radius_transfer.csv",index=False)
    print(df.groupby("D_factor")[["end_delta_c_mol_m3","end_delta_j_A_m2","voltage_cross_s","lag_s","n_upcross"]].agg(["min","max"]).round(4).to_string())
