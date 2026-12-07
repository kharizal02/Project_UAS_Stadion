import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.input_data import ROOT
from src.config import WAIT_THRESHOLD, SERVICE_LEVEL_TARGET, CHECKPOINTS

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='results/04_monte_carlo')
    p.add_argument('--out', default='results/05_final_analysis')
    args = p.parse_args()
    source = ROOT / args.input
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(source / 'replications.csv')
    R = int(d.replication.max())  # Jumlah replikasi
    rows = []
    for k in sorted(set([x for x in CHECKPOINTS if x <= R] + [R])):
        for name, g in d[d.replication <= k].groupby('scenario'):
            r = dict(
                reps=k,
                scenario=name,
                staff=int(g.staff.iloc[0]),
                mean_wait_s=g.mean_wait_s.mean(),
                mean_wait_ci95=1.96 * g.mean_wait_s.std() / np.sqrt(k),
                mean_system_s=g.mean_system_s.mean(),
                mean_session_p95_s=g.p95_wait_s.mean(),
                risk_wait_180_pct=100 * g.n_wait_ge_180.sum() / g.n.sum(),
                service_level_pct=100 * (1 - g.n_wait_ge_180.sum() / g.n.sum()),
                session_success_pct=100 * g.session_meets_target.mean(),
                max_queue=g.max_queue.mean(),
                util_pct=g.util_pct.mean()
            )
            r['meets_target'] = bool(r['mean_wait_s'] < WAIT_THRESHOLD and r['service_level_pct'] >= SERVICE_LEVEL_TARGET)
            rows.append(r)
    cv = pd.DataFrame(rows)  # Ringkasan konvergensi
    cv.to_csv(out / 'convergence.csv', index=False)
    f = cv[cv.reps == R].copy()
    f.to_csv(out / 'summary.csv', index=False)
    ok = f[f.meets_target].sort_values(['staff', 'mean_wait_s'])  # Pilih petugas minimum
    best = ok.scenario.iloc[0] if len(ok) else 'none'
    (out / 'recommendation.txt').write_text(f'Target: mean wait <180 s; pooled service level >=95%.\nRecommended: {best}\nMinimum staff among qualifying scenarios; tie broken by mean wait.\nAssumption-based model, not empirical stadium validation.\n')
    for col, title, limit in [
        ('mean_wait_s', 'Mean wait (s)', 180),
        ('risk_wait_180_pct', 'Share waiting >= 180 s (%)', 5),
        ('service_level_pct', 'Service level (%)', 95)
    ]:
        fig, ax = plt.subplots(figsize=(9, 5))
        ax.bar(f.scenario, f[col])
        ax.axhline(limit, ls='--', color='red', label='Target')
        ax.set(ylabel=title, title=f'{R} replications per scenario')
        ax.legend()
        fig.tight_layout()
        fig.savefig(out / f'{col}.png', dpi=150)
        plt.close(fig)
        fig, ax = plt.subplots(figsize=(9, 5))
        for name, g in cv.groupby('scenario'):
            ax.plot(g.reps, g[col], marker='o', label=name)
        ax.set(xscale='log', xlabel='Cumulative replications', ylabel=title, title='Convergence')
        ax.legend()
        fig.tight_layout()
        fig.savefig(out / f'convergence_{col}.png', dpi=150)
        plt.close(fig)
    for name in f.scenario:
        h = pd.read_csv(source / f'{name}_histogram.csv')
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(h.bin_left_s, h['count'] / h['count'].sum() * 100, width=10, align='edge')
        ax.axvline(180, ls='--', color='red')
        ax.set(
            xlabel='Wait (s)',
            ylabel='Share (%)',
            title=f'{name}: Monte Carlo wait distribution (last bin >=1200 s)'
        )
        fig.tight_layout()
        fig.savefig(out / f'{name}_histogram.png', dpi=150)
        plt.close(fig)
    print(f.to_string(index=False))
    print('Recommended:', best)
if __name__ == '__main__':
    main()
