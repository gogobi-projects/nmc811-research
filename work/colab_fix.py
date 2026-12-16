from pathlib import Path
import json
import sys
import subprocess
from unittest.mock import patch

original = Path("outputs/NMC811.ipynb")
nb = json.loads(original.read_text(encoding="utf-8"))
intro = """# Do particle size averages miss part of a battery’s voltage recovery?
**NMC811 cathode • Paired simulation study • Pilot and proposed tests**

Start a fresh CPU runtime. Run the first code cell and wait for the version confirmation. Then run the remaining cells in order. If Colab asks you to restart the session after installation, restart and rerun the first cell once. The optional study is off by default. Save your CSV and PNG files before closing the runtime.

**For the closest match to the original pilot**, choose Runtime → Change runtime type → Runtime Version → 2026.07 in [Colab](https://research.google.com/colaboratory/runtime-version-faq.html). This uses Python 3.12. The pilot ran locally with PyBaMM 25.10.2. Python 3.13 uses [PyBaMM 26.4.4](https://docs.pybamm.org/en/v26.4.4/source/examples/notebooks/models/DFN-with-particle-size-distributions.html). Check results after changing versions and use one version throughout your study.

The electrodes are hypothetical. No physical cell was built. The objective is to find out when a model needs more detail about particle sizes than an average and a standard deviation.
"""
setup = '''import os, sys, subprocess
os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
os.environ["OMP_NUM_THREADS"] = "1"
print("Python", sys.version.split()[0], flush=True)
if (3, 10) <= sys.version_info[:2] <= (3, 12):
    target = "25.10.2"
elif sys.version_info[:2] == (3, 13):
    target = "26.4.4"
else:
    raise RuntimeError("In Colab select Runtime → Change runtime type → Runtime Version → 2026.07 and rerun.")
print("Installing PyBaMM", target, flush=True)
subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet",
                       "pybamm==" + target, "matplotlib"])
import pybamm
if pybamm.__version__ != target:
    raise RuntimeError("Restart the session and run this cell again to load the selected version.")
print("Ready — PyBaMM", pybamm.__version__)
'''
nb["cells"][0]["source"]=intro.splitlines(True)
nb["cells"][1]["source"]=setup.splitlines(True)
nb["cells"][3]["source"]="".join(nb["cells"][3]["source"]).replace('if not hasattr(np, "trapz"):', 'if pybamm.__version__ == "25.10.2" and not hasattr(np, "trapz"):').replace('import numpy as np','import numpy as np\nimport pybamm').replace('import pybamm\nprint("PyBaMM", pybamm.__version__)','').splitlines(True)
for cell in nb["cells"]:
    if cell["cell_type"] == "code":
        compile("".join(cell["source"]),"<cell>","exec")
for version,expected in [((3,12),"25.10.2"),((3,13),"26.4.4")]:
    with patch.object(sys, "version_info", version), patch.object(subprocess, "check_call") as pip:
        exec(setup.split("import pybamm")[0],{})
        assert "pybamm=="+expected in pip.call_args.args[0]
dest=original.with_name("NMC811_Colab.ipynb")
dest.write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding="utf-8")
print(dest,len(nb["cells"]))
