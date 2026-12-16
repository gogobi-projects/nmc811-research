"""Reconstruct A-minus-B voltage using independently exported PyBaMM terms."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from local_model import crossing, solve_protocol

TERMS = {
    "positive_surface_ocp": ("X-averaged positive electrode open-circuit potential [V]", 1),
    "positive_reaction": ("X-averaged positive electrode reaction overpotential [V]", 1),
    "negative_surface_ocp": ("X-averaged negative electrode open-circuit potential [V]", -1),
    "negative_reaction": ("X-averaged negative electrode reaction overpotential [V]", -1),
    "solid_ohmic": ("X-averaged solid phase ohmic losses [V]", 1),
    "electrolyte_ohmic": ("X-averaged electrolyte ohmic losses [V]", 1),
    "electrolyte_concentration": ("X-averaged concentration overpotential [V]", 1),
    "sei_film": ("X-averaged SEI film overpotential [V]", 1),
}
TIME = np.arange(1, 3601)


def extract(factor, sign):
    sol, duration = solve_protocol(sign, rate=1, soc=0.6, mesh=(15,48,36), d_factor=factor)
    rest = sol.cycles[1]
    times = duration + TIME
    columns = {name: direction * rest[symbol](times) for name, (symbol, direction) in TERMS.items()}
    frame = pd.DataFrame(columns, index=TIME)
    frame["total"] = rest["Voltage [V]"](times)
    assert np.isfinite(frame.to_numpy()).all()
    return frame


def analyze(factor):
    a = extract(factor, 1)
    b = extract(factor, -1)
    diff = 1000 * (a-b)
    diff["sum_terms"] = diff[list(TERMS)].sum(axis=1)
    diff["closure"] = diff.total - diff.sum_terms
    diff.index.name = "rest_s"
    tc, count = crossing(TIME, diff.total.to_numpy())
    assert count == 1
    with ZipFile(ROOT/"data/radial_results.zip") as z:
        with z.open(f"D{factor:.1f}_nr48.csv") as trace:
            t, va, vb, g = np.loadtxt(trace, delimiter=",", skiprows=1).T
    np.testing.assert_array_equal(t,TIME)
    ref, n = crossing(t,g)
    assert n == 1 and abs(tc-ref)<0.1
    print(f"D={factor}, crossing {tc:.6f}, reference {ref:.6f}, max closure (mV) {diff.closure.abs().max():.8g}", flush=True)
    for time in (1, tc-60, tc, tc+60, 3600):
        print(f"D={factor} t={time:.3f}", {k:round(np.interp(time,TIME,diff[k]),7) for k in ["total",*TERMS]}, flush=True)
    diff.insert(0, "D_factor", factor)
    return diff


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        all_results = list(pool.map(analyze, [0.5, 1.0, 2.0]))
    pd.concat(all_results).to_csv(ROOT/"data/voltage_components.csv.gz", float_format="%.12g")
