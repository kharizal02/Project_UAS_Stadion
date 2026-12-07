import argparse
import subprocess
import sys
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--reps', type=int, default=10000)
a = p.parse_args()
for name in [
    '01_extract_data.py',
    '02_generate_raw_data.py',
    '03_distribution_analysis.py',
    '04_des_baseline.py',
    '05_des_scenarios.py',
    '06_monte_carlo.py',
    '07_result_analysis.py',
    '08_sensitivity.py'
]:
    subprocess.run(
        [sys.executable, name] + (['--reps', str(a.reps)] if name in ('06_monte_carlo.py', '08_sensitivity.py') else []),
        cwd=Path(__file__).resolve().parent,
        check=True
    )
