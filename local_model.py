import os
os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
import pybamm
# PyBaMM 25.10.2 still calls the former name of NumPy's trapezoidal integrator.
if pybamm.__version__ == "25.10.2" and not hasattr(np, "trapz"):
    np.trapz = np.trapezoid


def mix(x, sign, exp=np.exp):
    # x is radius divided by the Chen2020 cathode radius.
    # The weights are fractions of particle surface area.
    def peak(center):
        return exp(-0.5*((x-center)/0.10)**2) / (0.10*np.sqrt(2*np.pi))
    return 0.75*peak(1-0.15*sign) + 0.25*peak(1+0.45*sign)

def solve_protocol(sign, rate=1, soc=0.8, mesh=(10,12,24), d_factor=1.0, tight=False, period_s=1, outputs=None, pulse_s=None):
    nx, nr, nsize = mesh
    p = pybamm.ParameterValues("Chen2020")
    p = pybamm.get_size_distribution_parameters(p)
    mu = p["Positive particle radius [m]"]
    D = "Positive particle diffusivity [m2.s-1]"
    def density(R):
        return mix(R/mu, sign, pybamm.exp)/mu
    p.update({"Positive minimum particle radius [m]":0.1*mu,
              "Positive maximum particle radius [m]":1.9*mu,
              "Positive area-weighted particle-size distribution [m-1]":density,
              D:p[D]*d_factor})
    model = pybamm.lithium_ion.DFN(options={"particle size":"distribution"})
    pts = dict(x_n=nx, x_s=nx, x_p=nx, r_n=nr, r_p=nr, R_n=nsize, R_p=nsize)
    duration = int(round(360/rate)) if pulse_s is None else pulse_s
    ex = pybamm.Experiment([f"Discharge at {rate}C for {duration} seconds or until 2.5 V",
                            "Rest for 3600 seconds"], period=f"{period_s} seconds")
    sim = pybamm.Simulation(model, parameter_values=p, experiment=ex, var_pts=pts,
                            solver=pybamm.IDAKLUSolver(output_variables=outputs or [], rtol=1e-8 if tight else 1e-7, atol=1e-9 if tight else 1e-8))
    sol = sim.solve(initial_soc=soc)
    if len(sol.cycles)!=2 or abs(sol.cycles[0].t[-1]-duration)>1e-4 or abs(sol.t[-1]-duration-3600)>1e-4:
        raise RuntimeError("Early cutoff or incomplete run. Exclude the whole pair.")
    return sol, duration


def simulate(sign, rate=1, soc=0.8, mesh=(10,12,24), d_factor=1.0, tight=False):
    sol, duration = solve_protocol(sign, rate, soc, mesh, d_factor, tight)
    R = sol["Positive particle sizes [m]"].entries[:,0,0]*1e6
    weights = sol["X-averaged positive area-weighted particle-size distribution [m-1]"].entries[:,0]
    weights = weights/weights.sum()
    mean = R @ weights
    sd = np.sqrt((R-mean)**2 @ weights)
    skew = ((R-mean)/sd)**3 @ weights
    t = np.arange(1,3601)
    v = sol.cycles[1]["Voltage [V]"](duration+t)
    if not np.all(np.isfinite(v)):
        raise ValueError("Invalid rest voltage.")
    return R, weights, (mean, sd, skew), t, v
def crossing(t,g):
    idx=np.flatnonzero((g[:-1]>0)&(g[1:]<=0))
    if not len(idx):
        return np.nan,0
    i=idx[-1]
    return float(t[i]+(t[i+1]-t[i])*g[i]/(g[i]-g[i+1])),len(idx)

assert crossing(np.arange(1,4),np.array([2.,1.,-1.]))==(2.5,1)
assert np.isnan(crossing(np.arange(1,4),np.array([2.,1.,0.1]))[0])
