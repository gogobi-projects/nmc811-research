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

## 2026-12-15 | Starting-charge transfer at 1C

The PC completed the remaining 15 pairs at 40% starting SOC. With the existing 1x pair, the sweep covers 16 factors from 0.5 to 2.0. All factors produced exactly one downward crossing during the 3600 s rest. The matched crossing delay relative to the 60% traces increased from 15.73 s at 0.5x to 19.73 s at 2x. At 1x the two crossings occurred at 829.02 s and 811.94 s, respectively.

Applying the 60% equation directly to the 40% sweep underpredicted all 16 crossing times. Transfer RMSE was 17.90 s, mean underprediction was 17.75 s and maximum absolute error was 22.59 s. Refitting the same functional form at 40% gave t = 952.625/x - 121.221 s, fit RMSE 2.05 s and leave-one-factor-out RMSE 2.62 s. The offset-inverse form describes both simulated curves over this range, while its fitted coefficients depend on starting charge. The comparison holds nominal current, pulse duration, mesh and rest period fixed. Experimental validation and charge-specific mesh sensitivity remain open.

Reproduce the comparison from the repository root with one command.

```powershell
.venv/Scripts/python outputs/transfer40.py
```

The complete raw archive is in data/local48_1C_40pct.zip. The per-factor comparison is in outputs/transfer40.csv. The next comparison is 80% starting SOC under the same 1C protocol, with the 60% equation evaluated before refitting.

## 2026-12-15 | Three starting charges at 1C

The 80% sweep adds 16 independent particle-distribution pairs at 48 radial points. Every trace pair yielded one downward crossing. Across all 16 matched diffusivity factors the crossing occurred earliest at 60%, then at 80%, and latest at 40%. Moving from 60% to 80% delayed the crossing by 2.00 to 4.12 s. Moving from 60% to 40% delayed it by 15.73 to 19.73 s. These three sampled charges establish the ordering for this simulated pulse. Locating a minimum between sampled charges would require additional runs.

| Starting charge | Baseline crossing (s) | RMSE using fixed 60% equation (s) | Same-charge fit RMSE (s) | Same-charge leave-one-out RMSE (s) |
|---:|---:|---:|---:|---:|
| 40% | 829.02 | 17.90 | 2.05 | 2.62 |
| 60% | 811.94 | 1.61 (training) | 1.61 | 2.06 |
| 80% | 814.86 | 3.71 | 1.78 | 2.28 |

The 80% fit was t = 953.847/x - 136.932 s. The 60% equation's mean signed error (observed minus predicted) at 80% was 3.19 s, and its maximum absolute error was 6.99 s.

At baseline diffusivity we also repeated all three charges with 64 radial points. Refinement moved each absolute crossing about 1 s earlier. The 80%-minus-60% delay changed from 2.915 to 2.931 s, and the 40%-minus-60% delay from 17.081 to 17.115 s. This check supports the charge ordering at baseline diffusivity. Discretization error elsewhere in the sweep and physical accuracy remain separate questions.

The [80% sweep](data/local48_1C_80pct.zip) and [64-point traces](data/local64_1C_D1_SOC.zip) are archived with the [per-factor transfer errors](outputs/transfer80.csv) and [mesh comparison](outputs/soc_mesh.csv). The next independent test is discharge-rate transfer at fixed 60% starting charge and fixed nominal discharged capacity. Pulse duration therefore varies with current.

## 2026-12-15 | Discharge-rate transfer at three diffusivities

At 60% starting charge, the PC ran 0.5C for 720 s and 1.5C for 240 s, holding nominal discharged capacity equal to the reference 1C, 360 s pulse. At each rate the 0.5x, 1x and 2x diffusivity pairs yielded one downward crossing. Compared with matched 1C runs, crossings occurred 132.33–167.54 s earlier at 0.5C and 50.89–57.87 s later at 1.5C. The fixed 1C equation overpredicted the 0.5C times by 129.47–164.64 s and underpredicted the 1.5C times by 53.64–60.76 s. Current and pulse duration both change in this design. Three sampled diffusivities per added rate support a transfer check but leave the intervening curve shape unresolved.

The [rate-transfer table](outputs/rate_transfer_anchors.csv) can be regenerated with `.venv/Scripts/python outputs/rate_transfer_anchors.py`. The [draft results paragraph](outputs/results_draft.md) and [Figure 1](outputs/soc_contrasts.pdf) cover the completed starting-charge comparison.

## 2026-12-15 | Full discharge-rate transfer curves

The local PC completed 26 new distribution pairs. Together with the six earlier pairs, the two added rates each span all 16 diffusivities at 60% starting charge. All 32 traces had exactly one downward crossing in the one-hour rest. At every matched factor the ordering was 0.5C first, followed by 1C and then 1.5C.

| Rate | Pulse (s) | Slope (s) | Offset (s) | Fixed 1C RMSE (s) | Refit RMSE (s) | Leave-one-out RMSE (s) | Three-factor fit evaluated on 13 new factors, RMSE (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.5C | 720 | 931.386 | -268.175 | 149.75 | 5.32 | 6.86 | 6.40 |
| 1.5C | 240 | 959.975 | -91.580 | 54.39 | 0.83 | 1.06 | 1.01 |

The equation is t = slope/x + offset. One set of coefficients transfers poorly across these pulse protocols. The same functional form with rate-specific coefficients predicts held-out simulated diffusivities more accurately, especially at 1.5C. The scope is the tested diffusivity interval and protocols. For reproduction, run outputs/analyze_rate_sweep.py and outputs/plot_rate_errors.py using the project environment. The analysis combines the existing anchor archive and data/rate_transfer_interior.zip. [Full results](outputs/rate_sweep.csv) and [draft manuscript text](outputs/results_draft.md).

## 2026-12-15 | Measured 1C relaxation benchmark

Three LG M50 cells were fully charged and rested before their measured 5 A discharge to 2.5 V (step 17) and two-hour rest (step 18). The standard single-size, isothermal Chen2020 DFN in PyBaMM 26.4.4 was initialized at 100% SOC and 25 °C. It assumes an equilibrated initial state. Each simulation used its own recorded discharge current, linearly interpolated with the first sample extended to time zero, and stopped drawing current at the measured interruption time. The measured chamber temperatures averaged about 26.9 °C during rest. No parameter fitting or voltage alignment was applied.

The simulations were already 157–168 mV high at measured cutoff. Over the following two hours they overpredicted absolute voltage in every cell, with RMSE of 84–100 mV. The first-minute RMSE was 128–151 mV. Scores use model minus measured voltage on a uniform one-second grid beginning at 1 s after interruption. Measured voltages are linearly interpolated onto this grid to give equal weight to equal durations. This is a benchmark of an untuned baseline on published parameterization-study data. It does not directly measure the crossover between hypothetical distributions.

[Figure](outputs/chen_1C_benchmark.pdf) · [Error table](outputs/chen_1C_errors.csv) · [Analysis script](outputs/chen_1C_benchmark.py). Reproduce with `.venv/Scripts/python outputs/chen_1C_benchmark.py`.

**Data attribution.** Chang-Hui Chen, Ferran Brosa Planella, Kieran O'Regan, Dominika Gastol, W. Dhammika Widanage and Emma Kendrick (2020), experimental data for *Development of Experimental Techniques for Parameterization of Multi-scale Lithium-ion Battery Models*. The three original CSVs are bundled without changes in data/Chen2020_validation.zip. The plot and scores are derived here. [Dataset](https://doi.org/10.5281/zenodo.4032561) · [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/) · [Paper](https://doi.org/10.1149/1945-7111/ab9050).

## 2026-12-15 | Voltage rise relative to one second into rest

For each 1C cell replay, subtract the respective measured and simulated voltages at 1 s from their later values. This separates the absolute error at 1 s from the error in subsequent voltage rise. The first-second offset was +116 to +138 mV. By 60 s, modeled rise exceeded measured rise by 23–24 mV. By 7200 s, the rises were 216–220 mV in simulation and 284–288 mV in measurements, giving an underprediction of 64–71 mV. The change of sign shows a timing mismatch in recovery in addition to the initial voltage offset. The [per-cell table](outputs/chen_1C_recovery.csv) is generated by the existing benchmark script. This comparison tests the standard DFN on full discharges. Direct measurements of the two hypothetical particle populations are unavailable here.

## 2026-12-15 | Which voltage term reverses at rest?

At 1C and 60% starting charge, we replayed particle distributions A and B at 0.5x, 1x and 2x cathode diffusivity on the (15,48,36) mesh. We extracted independently evaluated DFN voltage terms at 1 s intervals. Each column is A minus B in mV with its sign in terminal voltage. The reconstruction sums the two electrodes' surface open-circuit potentials and reaction overpotentials (positive minus negative), solid and electrolyte ohmic terms, electrolyte concentration overpotential, and SEI film term. The cathode surface potential is averaged over particle sizes and electrode position. It differs from the potential evaluated at bulk cell SOC.

The sum reproduces the terminal difference to within 2.2e-10 mV over the three hour-long rest traces. This verifies bookkeeping, rather than physical accuracy. Terminal crossing times agree with archived traces within 0.003 s. Cathode surface OCP changes sign 0.235, 0.414 and 0.708 s after the terminal voltage gap, respectively, using linear interpolation of the one-second samples. At 1x the terminal gap decreases from +0.2473 to −0.2253 mV between 60 s before and 60 s after its crossing. The cathode surface OCP difference decreases from +0.2492 to −0.2239 mV over the same interval. At the crossing, the cathode surface OCP contributes +1.632 µV, cathode reaction overpotential +0.016 µV, and all other terms together −1.648 µV. The surface OCP reversal thus localizes the voltage crossover to the cathode in these simulations. Which particle radii contribute most to that reversal remains open.

Reproduce with `.venv/Scripts/python outputs/voltage_components.py` followed by `.venv/Scripts/python outputs/plot_voltage_components.py`. [Figure](outputs/voltage_components.pdf) · [Summary](outputs/voltage_components_summary.csv) · [Signed differences at each second](data/voltage_components.csv.gz).

## 2026-12-15 | Particle radii contributing to the baseline reversal

For the 1C, 60% starting-charge, baseline-diffusivity pair, the surface OCP in each of 36 particle-size bins was averaged through the cathode thickness. Multiplying those potentials by the respective normalized particle surface-area fractions reconstructed each distribution's PyBaMM cathode OCP within 1e-9 V throughout rest. We attributed the **change** across the terminal crossing (811.937 s). For each bin we computed wA ΔUA − wB ΔUB, where ΔU is the change from 60 s before to 60 s after crossing. This quantity is invariant to an arbitrary common potential datum. The 36 terms summed to −0.473042 mV, agreeing with the separately exported cathode OCP change within 1e-7 mV.

| Radius / reference radius | Contribution to change (mV) |
|---|---:|
| Below 0.7 | −0.384514 |
| 0.7 to below 1.0 | +0.762920 |
| 1.0 to below 1.3 | −1.067130 |
| 1.3 and above | +0.215682 |

The boundaries are midpoints between the four prescribed distribution peak centers. The 1.0–1.3 band made the largest downward contribution; the 0.7–1.0 band opposed it most strongly. The same ordering and signs held with half-windows of 30 and 120 s. In the symmetric decomposition of the 120 s change, the sum of (wA−wB)(ΔUA+ΔUB)/2 was −0.002150 mV and the sum of (wA+wB)(ΔUA−ΔUB)/2 was −0.470892 mV. Thus large reweighting contributions from different radii nearly cancel, while unequal recovery at matched radii accounts for most of the net decline under this accounting convention. The surface weights and the simulated recovery are coupled; these two arithmetic terms are not independent interventions.

[Figure](outputs/radius_attribution.pdf) · [Per-bin values and sensitivity windows](outputs/radius_attribution.csv) · [Reproduction script](outputs/radius_attribution.py).

## 2026-12-15 | Matched-radius surface lithium and interfacial current

At baseline diffusivity, 1C and 60% starting SOC, A and B started with equal surface lithium concentration at the same radii. The simulated 360 s discharge created a difference in every one of the 12 bins from 0.7 to 1.3 times the reference radius. At the final loaded sample, A minus B surface concentration ranged from −95.82 to −92.66 mol/m³. Cathode interfacial current density in A was less negative than in B by 0.02679 to 0.02981 A/m². Both quantities are averaged through the cathode thickness at each radius. The model sign convention gives negative current for cathode lithiation during discharge.

We sampled the final loaded and first zero-external-current states separately from the two solver steps. The concentration differences persisted continuously across the switch. Immediately after interruption, the 0.825× particles had positive interfacial current densities in both distributions (+0.06350 and +0.03630 A/m² in A and B). At 1.175× the currents were negative (−0.09736 and −0.12598 A/m²). This is consistent with internal redistribution at rest. Across all 36 bins the area-weighted mean current density agreed with the independently exported electrode average; the largest absolute mean during rest was 0.000021 A/m².

During rest the matched-radius A-minus-B current difference first reversed between 296.75 and 353.54 s, depending on radius. At the terminal crossover (about 812 s), surface concentrations in A were still lower by about 5 mol/m³ at all 12 radii. The matched-radius concentration differences switched sign at 845.01–845.76 s, estimated by linear interpolation. The timing distinguishes the weighted electrode-voltage crossing from equality of matched-radius surface states. These observables describe a coupled model trajectory; they do not isolate a unique cause of the different current histories.

[Full 1 s traces](data/matched_radius_states.csv.gz) · [Selected states, including both interruption limits](outputs/matched_radius_snapshots.csv) · [Figure](outputs/matched_radius_states.pdf). Run `.venv/Scripts/python outputs/matched_radius_states.py` to reproduce. Table columns c and j use mol/m³ and A/m² respectively; differences are A minus B.

## Matched-radius timing across cathode diffusivity

Under the same 1C pulse from 60% starting charge, A finished discharge with lower surface lithium concentration and less negative interfacial current than B at every matched radius in the two middle bands at 0.5x, 1x and 2x diffusivity. Each of the 36 comparisons showed one upward concentration crossing during rest. The crossing followed the respective terminal-voltage reversal by 33.06–33.91, 33.07–33.82 and 32.54–33.25 s. These interpolated lags describe three simulations sampled at one-second intervals. Their narrow spread motivates a protocol sensitivity check before treating the lag as a general time scale. [Per-radius results](outputs/radius_transfer.csv) and [reproduction script](outputs/radius_transfer.py).

## Equal-capacity pulse sensitivity of the matched-radius lag

At baseline cathode diffusivity and 60% initial SOC, twelve matched radii spanning 0.7–1.3 times the reference radius each showed one upward crossing of the A-minus-B surface lithium concentration difference during rest. We replayed the 0.5C and 1.5C pairs and reused the 1C baseline. Terminal crossings reproduced the archived rate sweep within 0.01 s. For 0.5C (720 s pulse), 1C (360 s), and 1.5C (240 s), the concentration crossover followed the terminal crossover by 32.07–33.00, 33.07–33.82 and 33.40–34.12 s, respectively. Each range spans radius bins from the same simulated pair. Event times use linear interpolation between one-second samples. These results support the ordering across the tested protocols. The small shifts in lag warrant a time-resolution and mesh check before interpreting rate dependence. Current and pulse duration co-vary in this comparison. [Per-radius results](outputs/radius_pulse.csv) · [Reproduction script](outputs/radius_pulse.py).

## Radial mesh and output sampling check for pulse-dependent lag

At baseline diffusivity and 60% initial charge, six independent solves increased the radial mesh in both electrodes from 48 to 64 points and shortened the output interval from 1 to 0.5 s. The 36 size bins, 15 through-cell points per region and solver tolerances were held fixed. Across 12 matched middle-band radii, refined lags were 32.07–33.00 s at 0.5C, 33.07–33.82 s at 1C and 33.40–34.12 s at 1.5C. The maximum absolute change from the prior lag was 0.00342 s. Rescoring the same fine traces at 1 s intervals changed the lag by at most 0.00015 s. Both crossings were linearly interpolated. At every matched radius the lag increased, by 0.77–1.00 s from 0.5C to 1C and by 0.29–0.33 s from 1C to 1.5C. This checks sensitivity of the lag to the selected numerical changes; it does not establish a continuum error bound or separate current from pulse duration. [Per-radius results](outputs/lag_refinement.csv) · [Reproduction script](outputs/lag_refinement.py).

## Fixed-duration countercheck

All three currents were applied for 360 s from 60% starting SOC at baseline diffusivity, with the refined 64-point radial mesh and 0.5 s output. Each pair had one terminal downward crossing, followed by one upward concentration crossing at each of the 12 matched middle-band radii. The 1C rerun reproduced the prior refined lags within 0.01 s.

| Rate | Nominal ending SOC | Terminal crossing (s into rest) | Lag across radii (s) |
|---|---:|---:|---:|
| 0.5C | 55% | 808.69 | 34.39–35.32 |
| 1C | 50% | 810.92 | 33.07–33.82 |
| 1.5C | 45% | 818.45 | 41.54–42.24 |

With equal-duration pulses, the lag dropped by 1.32–1.59 s at every matched radius from 0.5C to 1C, then increased by 8.10–8.50 s from 1C to 1.5C. Thus the voltage-first ordering transfers across the two designs, while the monotonic lag trend in the equal-capacity design does not. Fixing duration changes discharged capacity and ending SOC with rate, leaving their contributions unresolved. [Per-radius data](outputs/fixed_duration_lag.csv) and [reproduction script](outputs/fixed_duration_lag.py).

## Prior-art comparison and manuscript positioning

A targeted search covered many-particle voltage relaxation, NMC cathode particle-size distributions during rest, distribution skewness, and voltage crossover. Kirk et al. already connect distributions to slow LG M50 relaxation, the NCM811 rest-phase study compares distribution-dependent potential curves, and Šedajová et al. study interparticle communication. The manuscript therefore centers on the signed voltage crossing between mirrored, moment-matched distributions and its timing relative to concentration crossings at matched radii. No exact paired timing comparison was identified in this targeted set. Search coverage is insufficient to assert priority. The [introduction draft](outputs/introduction_draft.md) gives the source links, prediction and experimental boundary.
