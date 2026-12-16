import csv
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.optimize import curve_fit

root = Path(__file__).resolve().parent.parent
data = root / "data"
with ZipFile(data / "sweep48_1C_60pct.zip") as new, ZipFile(data / "radial_results.zip") as prior:
    rows = list(csv.DictReader(new.read("summary.csv").decode().splitlines()))
    x = np.array([float(row["D_factor"]) for row in rows])
    np.testing.assert_array_equal(x, np.arange(5, 21)/10)
    times = []
    for row, factor in zip(rows, x):
        source = row["source"]
        archive, name = (prior, f"D{factor:.1f}_nr48.csv") if source.startswith("prior ") else (new, source)
        with archive.open(name) as stream:
            t, a, b, g = np.loadtxt(stream, delimiter=",", skiprows=1).T
        np.testing.assert_array_equal(t, np.arange(1, 3601))
        assert np.isfinite([a,b,g]).all()
        np.testing.assert_allclose(g, 1000*(a-b), atol=1e-8, rtol=0)
        idx = np.flatnonzero((g[:-1]>0) & (g[1:]<=0))
        assert len(idx) == int(row["crossing_count"]) == 1
        i = idx[-1]
        tc = t[i] + g[i]/(g[i]-g[i+1])
        np.testing.assert_allclose(tc, float(row["crossover_s"]), rtol=0, atol=1e-7)
        times.append(tc)
y = np.array(times)
assert (np.diff(y)<0).all()
models = [
    ("inverse", lambda x,a: a/x, [800]),
    ("power", lambda x,a,b: a*x**(-b), [800,1]),
    ("offset inverse", lambda x,a,b: a/x+b, [970,-140])
]
residuals = [x,y]
for name, fn, guess in models:
    coef = curve_fit(fn,x,y,p0=guess)[0]
    residual = y-fn(x,*coef)
    held = []
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        params = curve_fit(fn,x[keep],y[keep],p0=guess)[0]
        held.append(y[i]-fn(x[i],*params))
    print(name, coef, "fit RMSE, LOO RMSE, max absolute residual (s)", np.sqrt(np.mean(residual**2)), np.sqrt(np.mean(np.square(held))), max(abs(residual)))
    residuals.extend([residual, held])
np.savetxt(root/"outputs/sweep48_residuals.csv", np.column_stack(residuals), delimiter=",", comments="", header="D_factor,time_s,inverse_res_s,inverse_loo_s,power_res_s,power_loo_s,offset_res_s,offset_loo_s")
