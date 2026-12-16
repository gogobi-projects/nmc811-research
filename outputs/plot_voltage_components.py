"""Plot the reconstructed rest voltage and quantify the cathode OCP crossing."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from voltage_components import TERMS, crossing

out = Path(__file__).resolve().parent
data = pd.read_csv(out.parent / "data/voltage_components.csv.gz")
fig, axes = plt.subplots(2, 3, figsize=(9, 4.9), sharey="row", layout="constrained")
rows = []
for j, (factor, d) in enumerate(data.groupby("D_factor")):
    t = d.rest_s.to_numpy()
    np.testing.assert_array_equal(t, np.arange(1, 3601))
    np.testing.assert_allclose(d[list(TERMS)].sum(axis=1), d.total, atol=1e-8, rtol=0)
    tc, n = crossing(t, d.total.to_numpy())
    oc, m = crossing(t, d.positive_surface_ocp.to_numpy())
    assert n == m == 1
    ax, detail = axes[:, j]
    ax.plot(t, d.total, color="black", lw=2.5, label="Terminal")
    ax.plot(t, d.positive_surface_ocp, "--", color="#e08a32", label="Cathode surface OCP")
    ax.axhline(0, lw=.6, color="gray")
    ax.axvline(tc, lw=.7, color="gray", ls=":")
    ax.set(title=f"{factor:g}× diffusivity", xlabel="Time at rest (s)")
    mask = abs(t-tc) <= 60
    detail.plot(t[mask]-tc, 1000*d.positive_reaction[mask], color="#955227",
                label="Cathode reaction")
    other = d[list(TERMS)[2:]].sum(axis=1)
    detail.plot(t[mask]-tc, 1000*other[mask], color="#166279", label="Remaining terms")
    detail.axhline(0, color="gray", lw=.6)
    detail.axvline(0, color="gray", lw=.7, ls=":")
    detail.set_xlabel("Time from crossing (s)")
    rows.append(dict(D_factor=factor, terminal_crossing_s=tc, cathode_ocp_crossing_s=oc,
                     lag_s=oc-tc, max_abs_closure_mV=d.closure.abs().max(),
                     cathode_ocp_at_crossing_uV=1000*np.interp(tc,t,d.positive_surface_ocp),
                     cathode_reaction_at_crossing_uV=1000*np.interp(tc,t,d.positive_reaction),
                     other_terms_at_crossing_uV=1000*np.interp(tc,t,other)))
axes[0,0].set_ylabel("A − B (mV)")
axes[1,0].set_ylabel("A − B (µV)")
fig.legend(*axes[0,0].get_legend_handles_labels(), loc="outside upper left", ncol=2, frameon=False)
fig.legend(*axes[1,0].get_legend_handles_labels(), loc="outside upper right", ncol=2, frameon=False)
fig.savefig(out / "voltage_components.pdf")
pd.DataFrame(rows).to_csv(out / "voltage_components_summary.csv",index=False,float_format="%.10g")
