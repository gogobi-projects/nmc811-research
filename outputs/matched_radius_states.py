"""Track the same cathode size bins on both sides of current interruption."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from local_model import crossing, pybamm, solve_protocol

OUT = ROOT / "outputs"
MU = pybamm.ParameterValues("Chen2020")["Positive particle radius [m]"]
VARIABLES = {
    "c": "X-averaged positive particle surface concentration distribution [mol.m-3]",
    "j": "X-averaged positive electrode interfacial current density distribution [A.m-2]",
}


def extract(sign, factor=1, rate=1):
    sol, duration = solve_protocol(sign, rate=rate, soc=.6, mesh=(15,48,36), d_factor=factor)
    pieces = []
    for step, cycle in zip(("discharge","rest"), sol.cycles, strict=True):
        r = cycle["Positive particle sizes [m]"].entries[:,0,0]
        times = np.arange((duration if step == "discharge" else 3600) + 1)
        relative = times - duration if step == "discharge" else times
        source_t = cycle.t - cycle.t[0]
        assert abs(source_t[-1]-times[-1]) < 1e-6
        current = cycle["Current [A]"].entries
        np.testing.assert_allclose(current, 5*rate if step == "discharge" else 0, atol=1e-10)
        state = {}
        for key, var in VARIABLES.items():
            raw = cycle[var].entries
            assert raw.shape == (len(r),len(source_t))
            state[key] = np.array([np.interp(times,source_t,row) for row in raw])
        weights = cycle["X-averaged positive area-weighted particle-size distribution [m-1]"].entries[:,0]
        weighted_j = (weights / weights.sum()) @ state["j"]
        aggregate = cycle["X-averaged positive electrode interfacial current density [A.m-2]"].entries
        np.testing.assert_allclose(weighted_j, np.interp(times, source_t, aggregate), atol=1e-8, rtol=1e-7)
        if step == "rest":
            print(f"sign {sign}: peak absolute mean rest current density {np.max(np.abs(weighted_j)):.6g} A/m^2")
            voltage = np.interp(times, source_t, cycle["Voltage [V]"].entries)
        keep = (r/MU >= .7) & (r/MU < 1.3)
        assert keep.sum() == 12
        idx = pd.MultiIndex.from_product([[step],r[keep]/MU,relative],
                                         names=["step","radius_over_mean","seconds_from_cutoff"])
        pieces.append(pd.DataFrame({k:v[keep].ravel() for k,v in state.items()},index=idx))
    return pd.concat(pieces), voltage


def main():
    a, va = extract(1)
    b, vb = extract(-1)
    pd.testing.assert_index_equal(a.index,b.index)
    df = a.add_suffix("_A").join(b.add_suffix("_B"))
    df["delta_c"] = df.c_A - df.c_B
    df["delta_j"] = df.j_A - df.j_B
    df = df.reset_index()
    assert np.isfinite(df.drop(columns="step")).all().all()
    tc, count = crossing(np.arange(1,3601), (va-vb)[1:])
    assert count==1 and abs(tc-811.9372)<.1
    df.to_csv(ROOT/"data/matched_radius_states.csv.gz",index=False,float_format="%.12g")
    snapshots = df[df.seconds_from_cutoff.isin([-360,-180,0,1,60,752,812,872,3600])]
    snapshots.to_csv(OUT/"matched_radius_snapshots.csv",index=False,float_format="%.12g")
    fig, axes = plt.subplots(2,2,figsize=(8,5),sharex=True,sharey="row",layout="constrained")
    for col, (lo,hi) in enumerate(((.7,1.),(1.,1.3))):
        band = df[(df.radius_over_mean>=lo)&(df.radius_over_mean<hi)]
        for rad, trace in band.groupby("radius_over_mean"):
            color = plt.cm.viridis(.1+.8*(rad-lo)/(hi-lo))
            for ax, key in zip(axes[:,col],["delta_c","delta_j"]):
                ax.plot(trace.seconds_from_cutoff,trace[key],color=color,lw=1.2)
        for ax in axes[:,col]:
            ax.axvline(0,color="black",ls=":",lw=.9)
            ax.axvline(tc,color="#923f28",ls="--",lw=.9)
            ax.axhline(0,color="gray",lw=.5)
            ax.set_xlim(-360,1000)
        axes[0,col].set_title(f"Radius / reference: {lo:g}–{hi:g}")
        axes[1,col].set_xlabel("Time from interruption (s)")
    axes[0,0].set_ylabel("Surface Li, A − B (mol/m³)")
    axes[1,0].set_ylabel("Interfacial current, A − B (A/m^2)")
    fig.savefig(OUT/"matched_radius_states.pdf")


if __name__ == "__main__":
    main()
