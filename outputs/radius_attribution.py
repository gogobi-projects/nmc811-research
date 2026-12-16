"""Attribute changes in cathode surface OCP across the baseline crossover by radius."""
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
T = np.arange(1, 3601)
MU = pybamm.ParameterValues("Chen2020")["Positive particle radius [m]"]


def extract(sign):
    sol, duration = solve_protocol(sign, rate=1, soc=.6, mesh=(15, 48, 36))
    rest = sol.cycles[1]
    r = rest["Positive particle sizes [m]"].entries[:, 0, 0]
    density = rest["X-averaged positive area-weighted particle-size distribution [m-1]"].entries[:, 0]
    np.testing.assert_allclose(np.diff(r), np.diff(r)[0], rtol=1e-10, atol=0)
    weights = density / density.sum()  # Equal-width finite-volume bins
    symbol = "X-averaged positive electrode open-circuit potential"
    profiles = rest[symbol + " distribution [V]"].entries
    assert profiles.shape == (len(r), len(rest.t))
    u = np.array([np.interp(duration + T, rest.t, row) for row in profiles])
    mean_u = rest[symbol + " [V]"](duration + T)
    np.testing.assert_allclose(weights @ u, mean_u, rtol=0, atol=1e-9)
    return r, weights, u, mean_u, rest["Voltage [V]"](duration + T)


def sample(matrix, time):
    return np.array([np.interp(time, T, row) for row in matrix])


def main():
    r, wa, ua, ma, va = extract(1)
    rb, wb, ub, mb, vb = extract(-1)
    np.testing.assert_array_equal(r, rb)
    tc, count = crossing(T, va-vb)
    assert count == 1
    archive = pd.read_csv(ROOT / "data/voltage_components.csv.gz")
    archived = archive.loc[archive.D_factor == 1]
    np.testing.assert_allclose(1000*(ma-mb), archived.positive_surface_ocp, atol=.001, rtol=0)
    # Midpoints between the four Gaussian peak centers (0.55, 0.85, 1.15, 1.45).
    band = np.digitize(r/MU, [.7, 1., 1.3])
    rows = []
    for half_window in (30, 60, 120):
        da = 1000 * (sample(ua, tc+half_window)-sample(ua, tc-half_window))
        db = 1000 * (sample(ub, tc+half_window)-sample(ub, tc-half_window))
        effect = wa*da-wb*db
        weights_part = (wa-wb)*(da+db)/2
        response_part = (wa+wb)*(da-db)/2
        np.testing.assert_allclose(weights_part+response_part, effect, atol=1e-12)
        target = 1000*(np.interp(tc+half_window,T,ma-mb)-np.interp(tc-half_window,T,ma-mb))
        np.testing.assert_allclose(effect.sum(), target, atol=1e-7)
        for i in range(len(r)):
            rows.append([half_window,tc,r[i]*1e6,r[i]/MU,band[i]+1,wa[i],wb[i],
                         da[i],db[i],effect[i],weights_part[i],response_part[i]])
    df = pd.DataFrame(rows,columns="half_window_s crossing_s radius_um radius_over_mean band area_fraction_A area_fraction_B rise_A_mV rise_B_mV weighted_change_mV weight_component_mV response_component_mV".split())
    df.to_csv(OUT/"radius_attribution.csv",index=False,float_format="%.12g")
    sums = df.groupby(["half_window_s","band"])[["weighted_change_mV","weight_component_mV","response_component_mV"]].sum()
    print(sums.round(6).to_string())
    d = df[df.half_window_s == 60]
    fig, ax = plt.subplots(figsize=(6.5,3.4),layout="constrained")
    ax.bar(d.radius_over_mean, d.weighted_change_mV, width=.045, color=np.where(d.weighted_change_mV<0,"#196477","#b55626"))
    ax.axhline(0,color="0.25",lw=.8)
    for edge in [.7,1.,1.3]:
        ax.axvline(edge, ls=":", color="0.5", lw=.8)
    ax.set(xlabel="Particle radius / Chen2020 cathode radius",ylabel="Contribution to change in A − B (mV)",
           title="Cathode surface potential, 60 s before to 60 s after crossover")
    ax.spines[["top","right"]].set_visible(False)
    fig.savefig(OUT/"radius_attribution.pdf")


if __name__ == "__main__":
    main()
