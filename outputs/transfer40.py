"""Reproduce the original 40% SOC comparison."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("soc_transfer.py")), run_name="__main__")
