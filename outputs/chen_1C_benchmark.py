"""Reproduce the three-cell, measured-current LG M50 baseline benchmark."""
import hashlib
import io
import os
from pathlib import Path
from zipfile import ZipFile

os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pybamm

out = Path(__file__).resolve().parent
checksums = {"02": "0bbf959cbfc367296ec69d7a74d2f5c1",
             "03": "a09cbd8eff0af55dfe9bc8728fa89908",
             "04": "f17615476283d2e15087165697ff9d7c"}
grid = np.arange(1, 7201)
fig, axes = plt.subplots(2, 3, figsize=(8, 4.8), sharex=True, sharey="row",
                         layout="constrained")
rows = []
rise_rows = []
with ZipFile(out.parent / "data/Chen2020_validation.zip") as archive:
    for col, (cell, digest) in enumerate(checksums.items()):
        raw = archive.read(f"LGM50_cell{cell}.csv")
        assert hashlib.md5(raw).hexdigest() == digest
        frame = pd.read_csv(io.BytesIO(raw), skiprows=13)
        discharge = frame.loc[frame.Step == 17]
        rest = frame.loc[frame.Step == 18]
        t = discharge["Step Time [s]"].to_numpy()
        amps = discharge["Current [A]"].to_numpy()
        rt = rest["Step Time [s]"].to_numpy()
        assert discharge.Md.eq("D").all() and np.allclose(amps, 5, atol=.01)
        assert rest.Md.eq("R").all() and rest["Current [A]"].eq(0).all()
        assert np.all(np.diff(t)>0) and np.all(np.diff(rt)>0)
        assert 0 < t[0] < 1 and rt[0] <= 1 and rt[-1] == 7200
        profile = np.column_stack((np.r_[0, t], np.r_[amps[0], amps]))
        experiment = pybamm.Experiment([
            pybamm.step.current(profile, duration=t[-1]),
            "Rest for 7200 seconds"], period="1 second")
        sim = pybamm.Simulation(pybamm.lithium_ion.DFN(),
                                parameter_values=pybamm.ParameterValues("Chen2020"),
                                experiment=experiment)
        pulse, recovery = sim.solve(initial_soc=1).cycles
        assert abs(pulse.t[-1]-t[-1]) < 1e-6 and abs(recovery.t[-1]-t[-1]-7200)<1e-6
        obs = np.interp(grid, rt, rest["Voltage [V]"])
        pred = recovery["Voltage [V]"](t[-1] + grid)
        err = 1000*(pred-obs)
        assert np.isfinite(err).all()
        measured_rise = 1000 * (obs - obs[0])
        modeled_rise = 1000 * (pred - pred[0])
        rise_error = modeled_rise - measured_rise
        np.testing.assert_allclose(err, err[0] + rise_error, atol=1e-8)
        rise_rows.append(dict(cell=f"LGM50_{cell}", offset_at_1s_mV=err[0],
                              rise_error_at_60s_mV=rise_error[59],
                              measured_rise_to_7200s_mV=measured_rise[-1],
                              modeled_rise_to_7200s_mV=modeled_rise[-1],
                              rise_error_at_7200s_mV=rise_error[-1],
                              rise_RMSE_1_7200s_mV=np.sqrt(np.mean(rise_error**2))))
        cutoff = pulse["Voltage [V]"].entries[-1]
        rows.append(dict(cell=f"LGM50_{cell}", discharge_s=t[-1],
                         measured_cutoff_V=discharge["Voltage [V]"].iloc[-1],
                         model_at_interruption_V=cutoff,
                         measured_chamber_rest_mean_C=rest["Temperature Chamber [degC]"].mean(),
                         rest_1_60s_RMSE_mV=np.sqrt(np.mean(err[:60]**2)),
                         rest_1_7200s_RMSE_mV=np.sqrt(np.mean(err**2)),
                         rest_1_7200s_bias_mV=err.mean(), error_at_7200s_mV=err[-1]))
        ax, residual = axes[:, col]
        ax.plot(grid, obs, color="#166279", label="Measured")
        ax.plot(grid, pred, "--", color="#a84a1c", label="Chen2020 DFN")
        ax.set_title(f"LG M50 cell {cell}")
        residual.plot(grid, err, color="#4a455e")
        residual.axhline(0, color="0.5", lw=.7)
        residual.set_xscale("log")
        residual.set_xlabel("Time at rest (s)")
        for panel in (ax, residual):
            panel.spines[["right", "top"]].set_visible(False)
axes[0,0].legend(frameon=False, fontsize=8)
axes[0,0].set_ylabel("Terminal voltage (V)")
axes[1,0].set_ylabel("Model − measured (mV)")
fig.savefig(out / "chen_1C_benchmark.pdf")
pd.DataFrame(rows).to_csv(out / "chen_1C_errors.csv", index=False, float_format="%.6f")
pd.DataFrame(rise_rows).to_csv(out / "chen_1C_recovery.csv", index=False, float_format="%.6f")
