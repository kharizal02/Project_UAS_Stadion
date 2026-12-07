import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.input_data import ROOT
from src.model import SCENARIOS, simulate, verify
from src.config import WAIT_THRESHOLD

def run(names, folder):
    verify()  # Verifikasi logika DES
    d = pd.read_csv(ROOT / 'data/raw_single_session.csv')
    out = ROOT / 'results' / folder
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    fig, ax = plt.subplots(figsize=(10, 5))
    for name in names:
        c, shared = SCENARIOS[name]
        detail, m, trace = simulate(d, c, shared)  # Jalankan skenario
        detail['system_s'] = detail.end_s - detail.arrival_s
        detail['wait_ge_180'] = detail.wait_s >= WAIT_THRESHOLD
        detail.to_csv(out / f'{name}_detail.csv', index=False)
        rows.append(dict(scenario=name, staff=c, queue='shared' if shared else 'separate', **m))
        ax.step(trace[:, 0] / 60 - 120, trace[:, 1], where='post', label=name)
        f, b = plt.subplots(figsize=(10, 4))
        b.plot(detail.arrival_s / 60 - 120, detail.wait_s, lw=0.8)
        b.axhline(WAIT_THRESHOLD, color='red', ls='--', label='180 s')
        b.set(
            xlabel='Minute relative to kickoff',
            ylabel='Wait (s)',
            title=f'{name}: individual waiting time'
        )
        b.legend()
        f.tight_layout()
        f.savefig(out / f'{name}_wait.png', dpi=150)
        plt.close(f)
        f, b = plt.subplots(figsize=(8, 4))
        b.hist(detail.wait_s, bins=35)
        b.axvline(WAIT_THRESHOLD, color='red', ls='--', label='180 s')
        b.set(xlabel='Wait (s)', ylabel='People', title=f'{name}: wait histogram')
        b.legend()
        f.tight_layout()
        f.savefig(out / f'{name}_histogram.png', dpi=150)
        plt.close(f)
    pd.DataFrame(rows).to_csv(out / 'summary.csv', index=False)
    ax.axvline(0, ls='--', color='black')
    ax.set(xlabel='Minute relative to kickoff', ylabel='Waiting people', title='DES fixed dataset')
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / 'queue.png', dpi=160)
    plt.close(fig)
    print(pd.DataFrame(rows)[[
        'scenario',
        'n',
        'mean_wait_s',
        'n_wait_ge_180',
        'service_level_pct'
    ]].to_string(index=False))
