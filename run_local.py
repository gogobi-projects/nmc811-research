import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

from local_model import crossing, np, pybamm, simulate


def run_case(case):
    rate, soc, factor, radial_points = case
    if pybamm.__version__ != "26.4.4":
        raise RuntimeError("Install pybamm==26.4.4")
    folder = Path(__file__).parent / "runs" / f"{rate:g}C_{soc:g}soc"
    if radial_points != 48:
        folder = folder / f"nr{radial_points}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"D{factor:.1f}.csv"
    if path.exists():
        data = np.loadtxt(path, delimiter=",", skiprows=1)
    else:
        settings = dict(rate=rate, soc=soc, mesh=(15, radial_points, 36), d_factor=factor)
        a = simulate(1, **settings)
        b = simulate(-1, **settings)
        np.testing.assert_allclose(a[2][:2], b[2][:2], rtol=1e-4)
        np.testing.assert_array_equal(a[-2], b[-2])
        data = np.column_stack((a[-2], a[-1], b[-1], 1000*(a[-1]-b[-1])))
    t, va, vb, gap = data.T
    np.testing.assert_array_equal(t, np.arange(1, 3601))
    assert np.isfinite(data).all()
    np.testing.assert_allclose(gap, 1000*(va-vb), atol=1e-8, rtol=0)
    if not path.exists():
        with NamedTemporaryFile(mode="w", dir=folder, delete=False) as tmp:
            np.savetxt(tmp, data, delimiter=",", header="rest_s,A_V,B_V,A_minus_B_mV", comments="")
        os.replace(tmp.name, path)
    return factor, crossing(t, gap)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rate", type=float, choices=(0.5, 1, 1.5), default=1)
    p.add_argument("--soc", type=float, choices=(0.4, 0.6, 0.8), default=0.6)
    p.add_argument("--factors", type=int, nargs="+", choices=range(5, 21), default=[10], help="Diffusivity in tenths of baseline")
    p.add_argument("--radial-points", type=int, choices=(48, 64), default=48)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    jobs = [(args.rate, args.soc, i/10, args.radial_points) for i in dict.fromkeys(args.factors)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for factor, result in pool.map(run_case, jobs):
            print(f"D={factor:g}, crossing seconds and count = {result}", flush=True)
