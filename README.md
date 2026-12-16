# NMC811 voltage relaxation after discharge

This repository studies how cathode particle-size distributions affect terminal voltage during rest in a simulated lithium-ion cell. Two hypothetical distributions share the same area-weighted mean radius and variance but have opposite skewness. We measure when their raw voltage difference crosses zero from above after discharge.

The reference comparison uses the PyBaMM 26.4.4 many-particle DFN with Chen2020 parameters, a 360 s discharge at 1C and a 3600 s rest. The cathode diffusivity sweep spans 0.5 to 2 times the baseline. The research log reports the empirical fits, their dependence on starting charge, and numerical checks. Experimental validation remains open.

- [Research log](RESEARCH_LOG.md) documents the findings and assumptions behind each checkpoint.
- [Data archives](data/) contain the simulated voltage traces.
- [Analysis and prior studies](outputs/) contains the audit scripts, notebooks, figures and result tables.
- [Local runner](run_local.py) executes independent simulation pairs on a PC and resumes completed pairs.

## Reproduce the starting-charge comparison on Windows

Run these commands from the repository root with uv and Python 3.13 available.

```powershell
uv venv --python 3.13 .venv
uv pip sync --python .venv/Scripts/python.exe requirements-windows.txt
.venv/Scripts/python outputs/audit48.py
.venv/Scripts/python outputs/soc_transfer.py --soc-percent 40
.venv/Scripts/python outputs/soc_transfer.py --soc-percent 80
.venv/Scripts/python outputs/soc_mesh.py
```

To generate a pair of voltage traces at 80% starting charge and baseline diffusivity, run the following command. The factor argument uses tenths, so 10 corresponds to the baseline. The default mesh uses 48 radial points. Add `--radial-points 64` for the refinement check.

```powershell
.venv/Scripts/python run_local.py --rate 1 --soc 0.8 --factors 10
```

[Conference manuscript (PDF)](manuscript/conference.pdf) · [Editable LaTeX source](manuscript/conference.tex). Compile from the manuscript directory with Tectonic.
