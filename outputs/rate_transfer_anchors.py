"""Audit the six rate-transfer pairs against the fixed 1C, 60% charge fit."""
import csv
from pathlib import Path
from zipfile import ZipFile

import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / "outputs"
reference = np.genfromtxt(out / "sweep48_residuals.csv", names=True, delimiter=",")
x = reference["D_factor"]
a, b = np.polyfit(1/x, reference["time_s"], 1)
rows = []
with ZipFile(root / "data/rate_transfer_anchors.zip") as archive:
    for rate in (0.5, 1.5):
        for factor in (0.5, 1.0, 2.0):
            with archive.open(f"{rate:g}C/D{factor:.1f}.csv") as trace:
                t, va, vb, gap = np.loadtxt(trace, delimiter=",", skiprows=1).T
            np.testing.assert_array_equal(t, np.arange(1, 3601))
            assert np.isfinite([va, vb, gap]).all()
            np.testing.assert_allclose(gap, 1000*(va-vb), atol=1e-8, rtol=0)
            idx = np.flatnonzero((gap[:-1] > 0) & (gap[1:] <= 0))
            crossing = np.nan
            if idx.size:
                i = idx[-1]
                crossing = t[i] + gap[i] / (gap[i]-gap[i+1])
            base = reference["time_s"][x == factor].item()
            predicted = a/factor + b
            rows.append([rate, int(360/rate), factor, idx.size, crossing, base,
                         crossing-base, predicted, crossing-predicted])
with (out / "rate_transfer_anchors.csv").open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["rate_C","pulse_s","D_factor","count","crossing_s","matched_1C_s",
                     "shift_s","fixed_prediction_s","observed_minus_predicted_s"])
    writer.writerows(rows)
