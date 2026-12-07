from pathlib import Path
import numpy as np
import pandas as pd
from functools import lru_cache
ROOT = Path(__file__).resolve().parents[1]
CONDITIONS = {'cepat': (6, 2, 2, 12), 'sedang': (9, 2, 5, 15), 'lambat': (12, 3, 5, 22)}

@lru_cache(None)
def rates():
    r = pd.read_csv(ROOT / 'data/figure12_laju_per_menit.csv')
    assert np.array_equal(r.minute_start, np.arange(-120, 30))
    return r.group_2_lambda.to_numpy()

def arrival_times(rng, r=None):
    """Exponential gaps with local mean 60/lambda_i seconds.
    Each minute is simulated independently; counts follow Poisson(lambda_i).
    Vectorized batches accelerate the same algorithm; there is no count cap.
    """
    r = rates() if r is None else np.asarray(r, dtype=float)
    active = np.flatnonzero(r > 0)
    scales = 60 / r[active]  # Mean selang lokal
    offsets = np.cumsum(rng.exponential(scale=scales[:, None], size=(len(active), 64)), axis=1)
    mask = offsets < 60  # Kedatangan sebelum batas menit
    chunks = [(active[:, None] * 60 + offsets)[mask]]
    for j in np.flatnonzero(mask[:, -1]):
        t = offsets[j, -1]
        extra = []
        while True:
            t += rng.exponential(scales[j])
            if t >= 60:
                break
            extra.append(active[j] * 60 + t)
        chunks.append(np.asarray(extra))
    return np.sort(np.concatenate(chunks))

def generate(seed=42, condition='sedang'):
    rng = np.random.default_rng(seed)
    srv = np.random.default_rng(np.random.SeedSequence([seed, 1]))
    a = arrival_times(rng)
    mu, sd, lo, hi = CONDITIONS[condition]
    s = srv.normal(mu, sd, len(a))
    bad = (s < lo) | (s > hi)
    while bad.any():  # Ulangi sampel di luar batas
        s[bad] = srv.normal(mu, sd, bad.sum())
        bad = (s < lo) | (s > hi)
    return pd.DataFrame({
        'id': np.arange(1, len(a) + 1),
        'arrival_s': a,
        'interarrival_s': np.diff(a, prepend=0),
        'service_s': s
    })
