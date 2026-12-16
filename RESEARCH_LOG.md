# NMC811 research log

## 2026-12-15 | Reference sweep and Windows reproduction

The target observable is the last downward zero crossing of raw cathode-distribution A minus B terminal voltage during rest. Earlier pilot and operating-condition screens also examined recovery relative to selected baseline times. That subtraction changes crossing times. The one-at-a-time grid audit identified particle radial resolution as the principal contributor to the shift at the reference condition.

The Colab archive adds 13 pairs (26 simulations). Three pairs come from radial_results.zip. Recomputing from all 16 raw traces verifies one crossing per pair and a monotonic decline from 1772.00 to 339.01 s. Model settings are Chen2020 MP-DFN, 1C for 360 s from 60% starting SOC, 3600 s rest, and grid (15,48,36). The hypothetical mirrored area-weighted size distributions match in mean and variance. The independent variable x is positive particle diffusivity divided by 4e-15 m²/s.

| Model | RMSE (s) | Leave-one-factor-out RMSE (s) |
|---|---:|---:|
| a/x | 58.245 | 64.519 |
| a x^(-b) | 11.459 | 16.365 |
| a/x + b | 1.608 | 2.061 |

The best of these models gives t = 955.300/x - 141.503 seconds on 0.5 to 2 times baseline. Its maximum absolute residual is 2.899 s. The 18-point fit gave 969.746/x - 141.987 with 1.606 s RMSE. Refinement changes the slope by 1.49% while preserving the residual scale. Leave-one-out errors describe prediction among simulated factors, including extrapolation when an endpoint is omitted. Physical accuracy, the mechanism and transfer across conditions remain open.

## Local execution

From the project root in PowerShell:

```powershell
uv venv --python 3.13 .venv
uv pip sync --python .venv/Scripts/python.exe requirements-windows.txt
.venv/Scripts/python outputs/audit48.py
.venv/Scripts/python run_local.py --rate 1 --soc 0.4 --factors 5 10 20 --workers 2
```

The local runner preserves the reference notebook equations, mesh, solver tolerances and rest sampling. Independent factor pairs can run in separate CPU processes. Each completed pair is written atomically under runs and validated on resume. Use a fresh run directory if model settings or dependencies change. Curated results belong in data or outputs before committing them. The Windows 1x reference produced a single crossing at 811.937203 s versus 811.940096 s archived. Maximum absolute raw-gap deviation was 0.0004432 mV. Colab wall-time and a parallel scaling benchmark are unavailable.

The first transfer check holds current and discharge duration fixed while lowering starting SOC to 40%. For the publication, quantify prediction error before refitting changed conditions, report missing or multiple crossings, and distinguish mesh sensitivity from model-fit error.

At 40% starting SOC, the first Windows pair at 1C and x = 1 gave one crossing at 829.021191 s, 17.084 s later than the matched Windows 60% pair. The 60% fit predicts 813.797 s, underpredicting this case by 15.224 s. One factor cannot establish the shape of the 40% curve. The raw trace is in data/local48_1C_40pct_D1.zip.
