from pathlib import Path
import json, shutil, csv
out=Path("../outputs")
cells=[]
def add(s,kind="markdown"):
    c=dict(cell_type=kind,metadata={},source=s.strip().splitlines(True))
    if kind=="code":
        if not s.startswith("%"): compile(s,"<cell>","exec")
        c.update(outputs=[],execution_count=None)
    cells.append(c)
def code(s): add(s,"code")
def read(name): return Path(name+".py").read_text(encoding="utf8")

add("""# Do particle size averages miss part of a battery’s voltage recovery?
**NMC811 cathode • Paired simulation study • Pilot and proposed tests**

Open this file in [Google Colab](https://colab.research.google.com/) using File → Upload notebook, or run it in Jupyter with Python 3.12. Use a fresh CPU runtime. Run the cells in order. If the installer asks for a restart, restart once and resume at the imports. Download the CSV and PNG files from the Files panel before closing a temporary runtime. The optional study takes longer and is off by default.

The pilot ran locally on Python 3.12 with PyBaMM 25.10.2. These are hypothetical electrodes. No physical cell was built. The objective is to find out when a model needs more detail about particle sizes than an average and a standard deviation.
""")
code('%pip install -q "pybamm==25.10.2" matplotlib')
add("""## 1 • Build two comparable cathodes

The positive electrode uses nickel, manganese and cobalt in an 8∶1∶1 ratio. A lithium ion has farther to travel inside a larger particle. In a simple diffusion model the characteristic time scales as radius squared divided by diffusivity. A mix of radii can therefore change the time course of voltage recovery after current stops.

Start from [Chen et al.](https://doi.org/10.1149/1945-7111/ab9050) and the [PyBaMM MP-DFN tutorial](https://docs.pybamm.org/en/v25.10.2/source/examples/notebooks/models/DFN-with-particle-size-distributions.html). MP-DFN is the many-particle Doyle–Fuller–Newman model. It tracks diffusion inside different particle sizes and transport through the cell. Use the same default lognormal negative electrode distribution in both runs. Keep the model isothermal at the parameter set's 25 °C. Hold loading, porosity and chemistry fixed.

Let μ = 5.22 µm. In mixture A, 75% of the surface area is assigned to a Gaussian centered on 0.85μ and 25% to a Gaussian at 1.45μ. In B the centers are 1.15μ and 0.55μ, respectively. Each component has standard deviation 0.10μ. Only radii between 0.10μ and 1.90μ are modeled. Surface fractions differ from particle count fractions.

The offsets cancel because 0.75 × (−0.15) + 0.25 × 0.45 = 0. The two distributions are mirror images. Check the actual grid before interpreting the difference. Their skewness has opposite signs, but other odd moments also change. Attribute any response to distribution shape as a whole.
""")
code(read("core"))
add("""## 2 • Discharge, then let the cell rest

Start at 80% state of charge. Draw 5 A for 360 seconds, removing 0.5 Ah from this nominal 5 Ah cell. Stop at 2.5 V if reached early and exclude that pair. At zero current, record 30 minutes of voltage. Use the same schedule for A and B.

For each mixture, subtract its own voltage 1 second into rest from the voltage at time t. Subtract B's recovery from A's and multiply by 1,000 for mV. The main endpoint is the gap at 600 seconds. Also report 60 and 1,800 seconds. This is a change from baseline, which can have a different sign from the raw voltage difference. Save both voltages.
""")
code(read("pilot").replace("from core import *","").replace('export(pilot,"pilot")','export(pilot,"coarse")'))
code(read("chart").replace('def show_pilot(result):','def show_pilot(result, name="coarse"):').replace('fig.savefig("pilot.png"','fig.savefig(name+".png"'))
add("""## 3 • Check numerical error

The grid tuple counts points across each cell region, within particle radii, and across particle sizes. Compare the pilot with a finer grid. Record the changes in the endpoint and the full curve. A suggested working tolerance is 0.1 mV at 600 seconds, chosen for this project. Where the response is comparable to the grid change, refine again and leave the sign unresolved until stable. Also test a tighter solver tolerance and a few extreme cases. A stable discretization does not establish experimental accuracy.
""")
code('''fine = compare(mesh=(15,18,36))
export(fine, "fine")
change = abs(fine[-1]-pilot[-1])
print("Grid change at 600 s (mV)", change[599])
print("Largest grid change over the rest (mV)", change.max())''')
add("""### Third grid

This is the most memory-intensive check. If it exceeds your runtime's available memory, keep the first two runs and report the remaining numerical uncertainty. The supplied pilot figure and CSV use the third grid. The local 600-second results were −1.130, −1.290 and −1.357 mV in order of refinement. At 60 seconds, the gap fell from 0.119 to 0.039 to 0.002 mV. Treat the early sign as unresolved.
""")
code('''refined = compare(mesh=(20,24,48))
export(refined, "pilot")
show_pilot(refined, "pilot")
change2 = abs(refined[-1]-fine[-1])
print("Second grid change at 600 s (mV)", change2[599])
print("Second maximum grid change (mV)", change2.max())''')
add("""## 4 • Proposed study

Before running, choose and justify the primary endpoint, then freeze the settings. The pilot informed this design. Set RUN_MATRIX to True to run 27 pairs (54 simulations) including the pilot condition at the finer resolution. Start each from a fresh initial state. At 0.5C, 1C and 1.5C use 720, 360 and 240 seconds respectively to keep charge removed fixed. Repeat at starting charges of 40%, 60% and 80%. Vary positive particle diffusivity by a factor of 0.5, 1 or 2 in both mixtures. These are sensitivity cases, not independent replicates or measured uncertainty bounds. If memory is limited, run one rate at a time, changing the summary filename between runs.

Plot a 3 × 3 heat map of the signed 600-second gap for each diffusivity with the same color scale. Mark failures and sign reversals. Report the range of effects and whether the conclusion holds when using 10 seconds as the recovery baseline. Save all runs. Avoid fitting a trend to selected cases or treating time points as separate batteries.
""")
code(read("sweep"))
add("""## 5 • Check the model against real data before writing

1. Download the three cell CSVs and read the units in [Chen et al.'s data archive](https://zenodo.org/records/4032561). Use the measured current and time to identify constant-current discharge segments. Check current sign, capacity and the preceding charge protocol. Reset time at the start of each segment.
2. Simulate the original single-size DFN with Chen2020 parameters and the same starting state, current, temperature and cutoff as the measurement. Use the first cell to debug alignment, then freeze the procedure and evaluate the other two. Interpolate model voltage to measured times only over their shared discharge interval. Report voltage RMSE in mV and the error in time to cutoff for each cell and rate. Do not extrapolate a stopped simulation. These are checks against the parameter source's validation data, not an independent test of the artificial mixtures.
3. Compare against [Kirk et al. on electrode heterogeneity](https://arxiv.org/abs/2006.12208), [their relaxation study](https://arxiv.org/abs/2104.12626) and [the cathode rest-phase study](https://www.sciencedirect.com/science/article/pii/S037877532400051X). Make a table of each paper's chemistry, distribution constraints, pulse and response. Check for prior work on matched moments before claiming originality.
4. The most useful next control is a second pair of shapes at matched mean and variance. For example, vary the 75% weight to 65%. Choose the lower center offset as √(0.0675 × 0.35/0.65) and the upper offset as √(0.0675 × 0.65/0.35), in units of μ. Mirror the centers for B. Keep the same within-peak width. Recheck the discretized moments.
5. Lead the paper with the controlled comparison. Include the distribution figure, a recovery plot and the sensitivity map. Explain what the model cannot establish about actual powders, detectable voltage changes, aging or performance. For ESEC, document your own decisions and verification, and follow the [AI disclosure rules](https://icesec.org/GuidelinesforAITools). Record the tool name, version and specific help received. 
""")
notebook=dict(cells=cells,metadata={"kernelspec":{"name":"python3","display_name":"Python 3","language":"python"}},nbformat=4,nbformat_minor=4)
(out/"NMC811.ipynb").write_text(json.dumps(notebook,ensure_ascii=False,indent=1),encoding="utf8")
for name in ["pilot.csv","pilot.png"]:
    shutil.copyfile(name,out/name)
assert len(list(csv.reader(open(out/"pilot.csv"))))==1801
print(len(cells),"cells")
