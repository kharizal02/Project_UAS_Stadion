from pathlib import Path
import numpy as np
import pandas as pd
import heapq
from src.config import WAIT_THRESHOLD, SERVICE_LEVEL_TARGET
ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {
    'S1': (2, False),
    'S2': (3, False),
    'S3': (4, False),
    'S4': (2, True),
    'S5': (3, True),
    'S6': (4, True)
}

def simulate(data, c, shared, seed=42):
    avail = [0.0] * c
    pending = [[] for _ in range(c)]
    records = []
    busy = np.zeros(c)
    tie_draws = np.random.default_rng(np.random.SeedSequence([int(seed), 20261207])).random(len(data))
    for i, row in enumerate(data.itertuples(index=False)):
        a = row.arrival_s
        s = row.service_s
        for q in pending:
            while q and q[0] <= a:
                heapq.heappop(q)
        if shared:  # FIFO bersama
            j = min(range(c), key=avail.__getitem__)
        else:
            lengths = [len(q) for q in pending]  # Okupansi tiap jalur
            shortest = min(lengths)
            candidates = [k for k in range(c) if lengths[k] == shortest]
            j = candidates[int(tie_draws[i] * len(candidates))]
        start = max(a, avail[j])  # Mulai pelayanan
        end = start + s  # Selesai pelayanan
        avail[j] = end
        heapq.heappush(pending[j], end)
        busy[j] += s
        records.append((row.id, a, s, j + 1, start, end, start - a))
    d = pd.DataFrame(
        records,
        columns=['id', 'arrival_s', 'service_s', 'server', 'start_s', 'end_s', 'wait_s']
    )
    arrivals = d.arrival_s.to_numpy()
    starts = d.start_s.to_numpy()
    ends = d.end_s.to_numpy()
    waits = d.wait_s.to_numpy()
    services = d.service_s.to_numpy()
    servers = d.server.to_numpy()
    events = []
    for a, b in zip(arrivals, starts):
        if b > a:
            events.extend([(a, 1), (b, -1)])
    events.sort(key=lambda p: (p[0], p[1]))  # Keluar antrean didahulukan
    q = 0
    peak = 0
    trace = [(0, 0)]
    for time, delta in events:
        q += delta
        peak = max(peak, q)
        trace.append((time, q))
    assert q == 0 and np.all(waits >= 0) and np.all(ends >= starts)
    for k in range(1, c + 1):
        mask = servers == k
        assert np.all(starts[mask][1:] >= ends[mask][:-1] - 1e-08)
    horizon = max(9000, float(ends.max()))
    staff_seconds = c * horizon
    metrics = {
        'n': len(d),
        'risk_wait_180_pct': 100 * (waits >= WAIT_THRESHOLD).mean(),
        'n_wait_ge_180': int((waits >= WAIT_THRESHOLD).sum()),
        'service_level_pct': 100 * (waits < WAIT_THRESHOLD).mean(),
        'mean_wait_s': waits.mean(),
        'p95_wait_s': np.quantile(waits, 0.95),
        'max_wait_s': waits.max(),
        'max_queue': peak,
        'util_pct': 100 * busy.sum() / staff_seconds,
        'mean_system_s': (ends - arrivals).mean(),
        'mean_service_s': services.mean(),
        'arrival_after_kickoff_pct': 100 * (arrivals >= 7200).mean(),
        'late_pct': 100 * (ends > 7200).mean(),
        'pre_kickoff_missed_pct': 100 * ((arrivals < 7200) & (ends > 7200)).sum() / max(1, (arrivals < 7200).sum()),
        'throughput_per_hour': len(d) / (horizon / 3600)
    }
    assert len(d) == len(data) and 0 <= metrics['util_pct'] <= 100
    if shared:  # FIFO bersama
        assert np.all(starts[1:] >= starts[:-1])
    return (d, metrics, np.asarray(trace))

def verify():
    d = pd.DataFrame({
        'id': [1, 2, 3],
        'type': ['ticket'] * 3,
        'arrival_s': [0, 1, 2],
        'service_s': [10.0, 10.0, 10.0]
    })
    r, m, _ = simulate(d, 1, True)
    assert np.allclose(r.wait_s, [0, 9, 18]) and m['max_queue'] == 2
    r, m, _ = simulate(d, 2, True)
    assert np.allclose(r.wait_s, [0, 0, 8]) and m['max_queue'] == 1
    d.arrival_s = [-300, -299, -298]
    r, _, _ = simulate(d, 1, True)
    assert r.start_s.iloc[0] == 0
    d = pd.DataFrame({
        'id': range(1, 6),
        'type': ['ticket'] * 5,
        'arrival_s': [0.0] * 5,
        'service_s': [10.0] * 5
    })
    for shared in (False, True):
        r, m, _ = simulate(d, 4, shared)
        assert np.allclose(r.wait_s, [0, 0, 0, 0, 10]) and m['max_queue'] == 1
        assert set(r.server) == {1, 2, 3, 4}
        assert np.isclose(m['mean_system_s'], 12)
    d = pd.DataFrame({
        'id': [1, 2, 3, 4],
        'type': ['ticket'] * 4,
        'arrival_s': [0.0, 1.0, 2.0, 7.0],
        'service_s': [15.0, 5.0, 5.0, 5.0]
    })
    pooled, _, _ = simulate(d, 2, True)
    assert pooled.wait_s.iloc[2] == 4
    for seed in range(100):
        separate, _, _ = simulate(d, 2, False, seed)
        if separate.wait_s.iloc[2] == 13:
            break
    else:
        raise AssertionError('Random tie never selected longer workload')
    assert separate.equals(simulate(d, 2, False, seed)[0])
    assert separate.wait_s.iloc[3] == 0 and separate.start_s.iloc[2] > separate.start_s.iloc[3]
    e = d.iloc[:3].copy()
    e.service_s = [5.0, 15.0, 5.0]
    assert simulate(e, 2, False, seed)[0].server.tolist() == separate.server.iloc[:3].tolist()
