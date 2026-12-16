"""Test the matched-radius lag across equal-capacity discharge protocols."""
from concurrent.futures import ProcessPoolExecutor
from radius_transfer import compare, np, pd, OUT


if __name__ == "__main__":
    archive = pd.read_csv(OUT/"rate_sweep.csv").query("D_factor == 1")
    baseline = pd.read_csv(OUT/"radius_transfer.csv").query("D_factor == 1").copy()
    columns = baseline.columns
    baseline["rate_C"] = 1.
    frames = [baseline]
    rates = [.5, 1.5]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for rate, rows in zip(rates, pool.map(compare, [1, 1], rates), strict=True):
            frame = pd.DataFrame(rows, columns=columns)
            np.testing.assert_allclose(frame.voltage_cross_s,
                archive.loc[archive.rate_C == rate, "time_s"].item(), atol=.01, rtol=0)
            np.testing.assert_allclose(frame.radius_over_mean, baseline.radius_over_mean)
            frame["rate_C"] = rate
            frames.append(frame)
    table = pd.concat(frames).sort_values(["rate_C","radius_over_mean"])
    table["pulse_s"] = 360/table.rate_C
    table.to_csv(OUT/"radius_pulse.csv", index=False)
    print(table.groupby("rate_C")[["voltage_cross_s","lag_s","n_upcross","end_delta_c_mol_m3"]].agg(["min","max"]).round(4))
