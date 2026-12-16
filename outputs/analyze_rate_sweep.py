"""Audit the completed 60% SOC rate sweeps and evaluate transfer and held-out fits."""
import csv
from pathlib import Path
from zipfile import ZipFile

import numpy as np

out = Path(__file__).resolve().parent
data = out.parent / "data"
reference = np.genfromtxt(out / "sweep48_residuals.csv", names=True, delimiter=",")
x = reference["D_factor"]
np.testing.assert_array_equal(x, np.arange(5, 21)/10)
matched = reference["time_s"]
design = np.column_stack((1/x, np.ones_like(x)))
anchors = np.isin(x, [0.5, 1.0, 2.0])


def fit(mask, values):
    return np.linalg.lstsq(design[mask], values[mask], rcond=None)[0]


def rmse(errors):
    return np.sqrt(np.mean(np.square(errors)))


def read_crossing(archive, name):
    with archive.open(name) as stream:
        t, va, vb, g = np.loadtxt(stream, delimiter=",", skiprows=1).T
    np.testing.assert_array_equal(t, np.arange(1, 3601))
    assert np.isfinite([va, vb, g]).all()
    np.testing.assert_allclose(g, 1000*(va-vb), rtol=0, atol=1e-8)
    indices = np.flatnonzero((g[:-1]>0) & (g[1:]<=0))
    if not len(indices):
        return np.nan, 0
    i = indices[-1]
    return t[i] + g[i]/(g[i]-g[i+1]), len(indices)


def write_table(name, columns, rows):
    with (out / name).open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns.split())
        writer.writerows(rows)


all_points = np.ones(len(x), dtype=bool)
fixed = design @ fit(all_points, matched)
rows, summaries = [], []
with (ZipFile(data / "rate_transfer_anchors.zip") as old,
      ZipFile(data / "rate_transfer_interior.zip") as new):
    for rate in (0.5, 1.5):
        readings = [read_crossing(old if anchor else new, f"{rate:g}C/D{factor:.1f}.csv")
                    for factor, anchor in zip(x, anchors)]
        y, counts = map(np.array, zip(*readings))
        if not np.all(counts == 1):
            raise ValueError(f"Review crossings before fitting at {rate}C: {counts}")
        coef = fit(all_points, y)
        refit = design @ coef
        anchor_prediction = design @ fit(anchors, y)
        loo = [y[i] - design[i] @ fit(np.arange(len(x)) != i, y) for i in range(len(x))]
        for i, factor in enumerate(x):
            rows.append([rate, factor, int(counts[i]), y[i], y[i]-matched[i],
                         fixed[i], y[i]-fixed[i], refit[i], y[i]-refit[i], loo[i],
                         anchor_prediction[i], int(not anchors[i])])
        summaries.append([rate, int(360/rate), *coef, rmse(y-fixed), rmse(y-refit),
                          rmse(loo), rmse((y-anchor_prediction)[~anchors]),
                          min(y-matched), max(y-matched)])
write_table("rate_sweep.csv", "rate_C D_factor crossings time_s shift_vs_1C_s fixed_1C_s fixed_error_s refit_s refit_error_s loo_error_s anchor_prediction_s held_out_from_anchors", rows)
write_table("rate_sweep_fits.csv", "rate_C pulse_s slope_s offset_s fixed_1C_RMSE_s refit_RMSE_s LOO_RMSE_s anchor_fit_13_held_out_RMSE_s min_shift_s max_shift_s", summaries)
