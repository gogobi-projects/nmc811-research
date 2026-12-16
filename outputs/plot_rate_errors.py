"""Plot errors from transferring the 1C coefficients and fitting within rate."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).resolve().parent
table = np.genfromtxt(out / "rate_sweep.csv", names=True, delimiter=",")
fig, axes = plt.subplots(2, 1, figsize=(5.0, 5.1), sharex=True, layout="constrained")
for ax, key, title in zip(axes, ("fixed_error_s", "loo_error_s"),
                          ("Coefficients transferred from 1C", "Within-rate leave-one-factor-out prediction")):
    ax.axhline(0, color="0.4", lw=0.8)
    for rate, marker, color in [(0.5, "s", "#9a4215"), (1.5, "o", "#166279")]:
        subset = table[table["rate_C"] == rate]
        ax.plot(subset["D_factor"], subset[key], marker=marker, ms=4,
                color=color, label=f"{rate:g}C")
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_ylabel("Observed − predicted (s)")
    ax.spines[["right", "top"]].set_visible(False)
axes[0].legend(frameon=False, loc="center right", ncols=2)
axes[1].set_xlabel("Cathode diffusivity / baseline diffusivity")
fig.savefig(out / "rate_prediction_errors.pdf")
