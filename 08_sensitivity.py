import argparse
import subprocess
import sys
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.input_data import ROOT, CONDITIONS

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--reps', type=int, default=10000)
    a = p.parse_args()
    out = ROOT / 'results/06_sensitivity'
    out.mkdir(parents=True, exist_ok=True)

    def run_condition(item):
        condition, (mu, sd, lo, hi) = item
        folder = f'results/06_sensitivity/{condition}'
        subprocess.run(
            [sys.executable, '06_monte_carlo.py', '--reps', str(a.reps), '--out', folder, '--service', str(mu), str(sd), str(lo), str(hi)],
            cwd=ROOT,
            check=True
        )
        subprocess.run(
            [sys.executable, '07_result_analysis.py', '--input', folder, '--out', folder],
            cwd=ROOT,
            check=True
        )
        f = pd.read_csv(ROOT / folder / 'summary.csv')
        f.insert(0, 'condition', condition)
        return f
    with ThreadPoolExecutor(max_workers=3) as pool:  # Tiga kondisi berjalan paralel
        frames = list(pool.map(run_condition, CONDITIONS.items()))
    f = pd.concat(frames, ignore_index=True)
    f.to_csv(out / 'summary.csv', index=False)
    rec = []
    for condition, g in f.groupby('condition'):
        ok = g[g.meets_target].sort_values(['staff', 'mean_wait_s'])
        rec.append((condition, ok.scenario.iloc[0] if len(ok) else 'none'))
    robust = f.groupby('scenario').meets_target.all()  # Lolos semua kondisi
    ok = f[(f.condition == 'sedang') & f.scenario.isin(robust[robust].index)].sort_values(['staff', 'mean_wait_s'])
    rec.append(('semua kondisi', ok.scenario.iloc[0] if len(ok) else 'none'))
    pd.DataFrame(rec, columns=['condition', 'recommended']).to_csv(out / 'recommendation.csv', index=False)
    for col, label, limit in [
        ('mean_wait_s', 'Mean wait (s)', 180),
        ('risk_wait_180_pct', 'Risk >=180 s (%)', 5)
    ]:
        fig, ax = plt.subplots(figsize=(10, 5))
        f.pivot(index='scenario', columns='condition', values=col)[['cepat', 'sedang', 'lambat']].plot.bar(ax=ax)
        ax.axhline(limit, ls='--', color='red')
        ax.set(ylabel=label, title=f'Sensitivity: {a.reps} replications per scenario per condition')
        fig.tight_layout()
        fig.savefig(out / f'{col}.png', dpi=150)
        plt.close(fig)
    (out / 'parameters.json').write_text(json.dumps(
        {'reps_per_scenario': a.reps, 'conditions': {k: dict(zip(['mu', 'sigma', 'min', 'max'], v)) for k, v in CONDITIONS.items()}, 'wait_threshold_s': 180, 'service_level_target_pct': 95, 'sensitivity_experiments': 18 * a.reps, 'note': 'Nominal assumed truncated Normal; main uses fitted synthetic parameters.'},
        indent=2
    ))
    print(f.to_string(index=False))
    print(rec)
if __name__ == '__main__':
    main()
