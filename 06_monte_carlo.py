import argparse
import json
import numpy as np
import pandas as pd
from scipy.stats import truncnorm
from src.input_data import ROOT, rates, generate, arrival_times
from src.model import SCENARIOS, simulate
from src.fast import schedule
from src.config import WAIT_THRESHOLD, SERVICE_LEVEL_TARGET, CHECKPOINTS

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--reps', type=int, default=10000)
    p.add_argument('--out', default='results/04_monte_carlo')
    p.add_argument('--service', nargs=4, type=float, metavar=('MU', 'SD', 'MIN', 'MAX'))
    args = p.parse_args()
    assert args.reps >= 2
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((ROOT / 'data/distribution_parameters.json').read_text())
    mu = meta['service_fit']['mu']
    sd = meta['service_fit']['sigma']
    lo = meta['service_generator']['min']
    hi = meta['service_generator']['max']
    r = rates()
    rows = []
    if args.service is not None:
        mu, sd, lo, hi = args.service
    assert sd > 0 and 0 < lo < hi
    sample = generate(42)  # Verifikasi mesin DES dipercepat
    a = sample.arrival_s.to_numpy()
    s = sample.service_s.to_numpy()
    tie = np.random.default_rng(np.random.SeedSequence([42, 20261207])).random(len(a))
    for name, (c, shared) in SCENARIOS.items():
        b, e, j = schedule(a, s, tie, c, shared)
        d, _, _ = simulate(sample, c, shared, 42)
        assert np.allclose(b, d.start_s) and np.allclose(e, d.end_s) and np.array_equal(j, d.server)
    bins = np.r_[np.arange(0, 1201, 10), np.inf]
    hist = {k: np.zeros(len(bins) - 1, dtype=np.int64) for k in SCENARIOS}
    for rep in range(1, args.reps + 1):
        seed = 41 + rep  # Seed replikasi
        rng = np.random.default_rng(seed)
        a = arrival_times(rng, r)  # Kedatangan acak
        srv = np.random.default_rng(np.random.SeedSequence([seed, 1]))
        s = truncnorm.rvs(
            (lo - mu) / sd,
            (hi - mu) / sd,
            loc=mu,
            scale=sd,
            size=len(a),
            random_state=srv
        )
        tie = np.random.default_rng(np.random.SeedSequence([seed, 20261207])).random(len(a))
        for name, (c, shared) in SCENARIOS.items():
            b, e, j = schedule(a, s, tie, c, shared)
            w = b - a  # Waktu tunggu
            bad = w >= WAIT_THRESHOLD  # Pelanggaran ambang
            sl = 100 * (~bad).mean()
            mask = w > 0
            ts = np.r_[a[mask], b[mask]]
            ds = np.r_[np.ones(mask.sum()), -np.ones(mask.sum())]
            order = np.lexsort((ds, ts))
            peak = np.cumsum(ds[order]).max(initial=0)  # Puncak antrean
            hist[name] += np.histogram(w, bins)[0]
            horizon = max(9000, e.max())
            rows.append((
                rep,
                seed,
                name,
                c,
                len(a),
                w.mean(),
                np.quantile(w, 0.95),
                w.max(),
                (e - a).mean(),
                int(bad.sum()),
                100 * bad.mean(),
                sl,
                int(w.mean() < WAIT_THRESHOLD and sl >= SERVICE_LEVEL_TARGET),
                int(peak),
                100 * s.sum() / (c * horizon)
            ))
        if rep in CHECKPOINTS:
            print('Completed', rep, flush=True)
    cols = [
        'replication',
        'seed',
        'scenario',
        'staff',
        'n',
        'mean_wait_s',
        'p95_wait_s',
        'max_wait_s',
        'mean_system_s',
        'n_wait_ge_180',
        'risk_wait_180_pct',
        'service_level_pct',
        'session_meets_target',
        'max_queue',
        'util_pct'
    ]
    df = pd.DataFrame(rows, columns=cols)
    df.to_csv(out / 'replications.csv', index=False)
    for name, h in hist.items():
        pd.DataFrame({
            'bin_left_s': bins[:-1],
            'bin_right_s': bins[1:],
            'count': h
        }).to_csv(out / f'{name}_histogram.csv', index=False)
    print('Total experiments:', len(df))
if __name__ == '__main__':
    main()
