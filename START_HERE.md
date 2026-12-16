Current continuation: see [RESEARCH_LOG.md](RESEARCH_LOG.md) for the verified 48-point sweep and local PC workflow. The Colab instructions below are the original handoff.

# NMC811 battery research | Handoff, December 15, 2026
Goal: submit and present a computational materials conference paper, with an acceptance decision by September 2027. ESEC 2027 was the tentative target. Recheck dates, fees, online author presentation, student eligibility and AI disclosure rules before submission.

## Resume here
Open this entire folder in Codex. Read this file first. The next notebook is outputs/NMC811_sweep48.ipynb. Upload it to Google Colab and run all cells with defaults. If sweep48_1C_60pct.zip already exists elsewhere, bring it into data and analyze it before rerunning. No completed sweep48 ZIP was found in the original Downloads directory. Download results into data. The default run adds 13 new pairs and reuses 3 from radial_results.zip. The new notebook was dry-tested only. The setup cell installs its own simulation dependencies.

## Research status
PyBaMM 26.4.4, Chen2020 MP-DFN. Two hypothetical mirrored area-weighted cathode particle radius distributions with matched mean and variance. Only the positive particle diffusivity is varied within the main sweep. Primary outcome is the last downward zero crossing of raw A minus B voltage during rest. Recovery from a chosen baseline is a separate outcome. Do not conflate the two.
Five prior studies in data total 140 simulation runs excluding the pilot, including repeats. At 1C, 60% starting charge, 360 s discharge, 3600 s rest, the original 18-point radial fit was t(s) = 969.746 / x - 141.987, x = D/(4e-15 m^2/s). Its 1.61 s fit RMSE does not measure physical accuracy. At 48 points the three times were 1772.00, 811.94, 339.01 s for 0.5x, 1x, 2x respectively. Last refinement shifts were 0.21-0.25%. Refit the 16 cases at 48 points, compare residuals and held-out errors, then assess dependence on charge and discharge rate. The mechanism, originality, and experimental validation remain open. Do not claim a universal law. Data source for baseline validation: https://zenodo.org/records/4032561

## Files
data contains the original five ZIPs. Keep those zipped. outputs contains all notebooks, figures, tables and analysis scripts. Run scripts in a separate scratch folder to avoid overwriting figures. With numpy, scipy and matplotlib installed, run python ../outputs/radial_audit.py ../data from a scratch folder directly under this root. For analyze.py pass ../data/diffusivity_results.zip instead. The work folder includes earlier code for provenance. Some early scripts use the original PC's Downloads folder or recreate older notebooks. The full chat, local packages and temporary runtime state are excluded.

