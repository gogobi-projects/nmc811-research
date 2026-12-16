"""Audit the archived local 40% SOC sweep and test transfer of the 60% SOC equation."""
from pathlib import Path
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
reference = np.loadtxt(OUT / "sweep48_residuals.csv", delimiter=",", skiprows=1)
x, t60 = reference[:, :2].T
np.testing.assert_array_equal(x, np.arange(5, 21) / 10)
design = np.column_stack((1 / x, np.ones_like(x)))
coef60 = np.linalg.lstsq(design, t60, rcond=None)[0]
predicted = design @ coef60
times, counts = [], []
with ZipFile(ROOT / "data/local48_1C_40pct.zip") as archive:
    for factor in x:
        with archive.open(f"D{factor:.1f}.csv") as stream:
            t, a, b, gap = np.loadtxt(stream, delimiter=",", skiprows=1).T
        np.testing.assert_array_equal(t, np.arange(1, 3601))
        assert np.isfinite([a, b, gap]).all()
        np.testing.assert_allclose(gap, 1000 * (a - b), rtol=0, atol=1e-8)
        indices = np.flatnonzero((gap[:-1] > 0) & (gap[1:] <= 0))
        counts.append(len(indices))
        tc = np.nan
        if len(indices):
            i = indices[-1]
            tc = t[i] + gap[i] / (gap[i] - gap[i + 1])
        times.append(tc)

t40 = np.array(times)
error = t40 - predicted
table = np.column_stack((x, counts, t40, t60, t40-t60, predicted, error))
np.savetxt(OUT / "transfer40.csv", table, delimiter=",", fmt="%.8f", comments="",
           header="D_factor,downward_crossings,t40_s,t60_s,matched_shift_s,predicted_from60_s,observed_minus_predicted_s")
print("Downward crossing counts:", counts)
if all(count == 1 for count in counts):
    rmse = lambda e: np.sqrt(np.mean(e**2))
    coef40 = np.linalg.lstsq(design, t40, rcond=None)[0]
    loo = []
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        fit = np.linalg.lstsq(design[keep], t40[keep], rcond=None)[0]
        loo.append(t40[i] - design[i] @ fit)
    print("Transfer RMSE, mean signed error and maximum absolute error (s):",
          rmse(error), error.mean(), max(abs(error)))
    print("40% fit coefficients, RMSE and leave-one-out RMSE:",
          *coef40, rmse(t40 - design @ coef40), rmse(np.array(loo)))
    print("Range of matched shifts (s):", min(t40-t60), max(t40-t60))
