"""Audit an archived local SOC sweep and test transfer of the 60% SOC equation."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--soc-percent", type=int, choices=(40, 80), default=40)
soc = parser.parse_args().soc_percent

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
reference = np.loadtxt(OUT / "sweep48_residuals.csv", delimiter=",", skiprows=1)
x, t60 = reference[:, :2].T
np.testing.assert_array_equal(x, np.arange(5, 21) / 10)
design = np.column_stack((1 / x, np.ones_like(x)))
coef60 = np.linalg.lstsq(design, t60, rcond=None)[0]
predicted = design @ coef60
times, counts = [], []
with ZipFile(ROOT / f"data/local48_1C_{soc}pct.zip") as archive:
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

target = np.array(times)
error = target - predicted
table = np.column_stack((x, counts, target, t60, target-t60, predicted, error))
np.savetxt(OUT / f"transfer{soc}.csv", table, delimiter=",", fmt="%.8f", comments="",
           header=f"D_factor,downward_crossings,t{soc}_s,t60_s,matched_shift_s,predicted_from60_s,observed_minus_predicted_s")
print("Downward crossing counts:", counts)
if all(count == 1 for count in counts):
    rmse = lambda e: np.sqrt(np.mean(e**2))
    coef_target = np.linalg.lstsq(design, target, rcond=None)[0]
    loo = []
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        fit = np.linalg.lstsq(design[keep], target[keep], rcond=None)[0]
        loo.append(target[i] - design[i] @ fit)
    print("Transfer RMSE, mean signed error and maximum absolute error (s):",
          rmse(error), error.mean(), max(abs(error)))
    print(f"{soc}% fit coefficients, RMSE and leave-one-out RMSE:",
          *coef_target, rmse(target - design @ coef_target), rmse(np.array(loo)))
    print("Range of matched shifts (s):", min(target-t60), max(target-t60))
