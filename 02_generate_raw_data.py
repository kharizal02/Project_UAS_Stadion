import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.input_data import ROOT, rates, generate

def main():
    out = ROOT / 'data'
    d = generate()  # Bangkitkan satu sesi sintetis
    d.to_csv(out / 'raw_single_session.csv', index=False)
    assert d.equals(generate()) and d.service_s.between(5, 15).all()  # Verifikasi data dan batas pelayanan
    r = rates()  # Laju Group 2
    pd.DataFrame({
        'minute_start': np.arange(-120, 30),
        'lambda': r,
        'mean_local_gap_s': np.divide(60, r, out=np.full_like(r, np.inf), where=r > 0)
    }).to_csv(out / 'arrival_rates.csv', index=False)
    d[['interarrival_s', 'service_s']].describe().to_csv(out / 'input_statistics.csv')
    fig, ax = plt.subplots(2, 2, figsize=(10, 7))
    t = np.arange(-120, 30)
    ax[0, 0].plot(t, r)
    ax[0, 0].set(
        title='Figure 12 Group 2: profil laju',
        ylabel='Orang/menit',
        xlabel='Menit relatif kickoff'
    )
    ax[0, 1].bar(t, np.histogram(d.arrival_s, bins=np.arange(151) * 60)[0])
    ax[0, 1].set(title='Realisasi satu sesi sintetis', xlabel='Menit relatif kickoff')
    ax[1, 0].hist(d.interarrival_s, bins=40)
    ax[1, 0].set(title='Selang kedatangan global', xlabel='Detik')
    ax[1, 1].hist(d.service_s, bins=25)
    ax[1, 1].set(title='Durasi pelayanan sintetis', xlabel='Detik')
    fig.tight_layout()
    fig.savefig(out / 'input_analysis.png', dpi=160)
    plt.close(fig)
    print(f'Data satu sesi: {len(d)} penonton. Ekspektasi: {r.sum():.3f}. Belum DES.')
if __name__ == '__main__':
    main()
