"""Compare 48- and 64-point particle radial meshes at baseline diffusivity and 1C."""
import csv
from pathlib import Path
from zipfile import ZipFile

import numpy as np

root = Path(__file__).resolve().parents[1]
data = root / "data"
sources = {
    40: ("local48_1C_40pct.zip", "D1.0.csv"),
    60: ("radial_results.zip", "D1.0_nr48.csv"),
    80: ("local48_1C_80pct.zip", "D1.0.csv"),
}


def crossing_time(archive_name, trace_name):
    with ZipFile(data / archive_name) as archive, archive.open(trace_name) as stream:
        t, va, vb, g = np.loadtxt(stream, delimiter=",", skiprows=1).T
    np.testing.assert_array_equal(t, np.arange(1, 3601))
    assert np.isfinite([va, vb, g]).all()
    np.testing.assert_allclose(g, 1000 * (va - vb), atol=1e-8, rtol=0)
    indices = np.flatnonzero((g[:-1] > 0) & (g[1:] <= 0))
    assert len(indices) == 1
    i = indices[0]
    return t[i] + g[i] / (g[i] - g[i + 1])


times = {}
for soc, source in sources.items():
    old = crossing_time(*source)
    new = crossing_time("local64_1C_D1_SOC.zip", f"soc{soc}_D1.0.csv")
    times[soc] = np.array([old, new])

with (root / "outputs/soc_mesh.csv").open("w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["SOC_pct", "t48_s", "t64_s", "refinement_s",
                     "vs60_at48_s", "vs60_at64_s", "contrast_change_s"])
    for soc, pair in times.items():
        shifts = pair - times[60]
        writer.writerow([soc, *pair, pair[1] - pair[0], *shifts, shifts[1] - shifts[0]])
