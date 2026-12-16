"""Render the starting-charge contrasts from the archived transfer tables."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).resolve().parent
fig, ax = plt.subplots(figsize=(4.8, 3.1), layout="constrained")
for soc, color, marker in [(40, "#9a4215", "s"), (80, "#166279", "o")]:
    table = np.genfromtxt(out / f"transfer{soc}.csv", delimiter=",", names=True)
    ax.plot(table["D_factor"], table["matched_shift_s"], marker=marker,
            color=color, markersize=4, label=f"{soc}% starting charge")
ax.set(xlabel="Cathode diffusivity / baseline diffusivity",
       ylabel="Crossing delay relative to 60% (s)", ylim=(0, 22))
ax.grid(axis="y", alpha=0.25)
ax.legend(frameon=False, loc="center left")
ax.spines[["right", "top"]].set_visible(False)
fig.savefig(out / "soc_contrasts.pdf")
