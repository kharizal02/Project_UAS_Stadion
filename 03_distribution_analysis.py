"""Diagnostics of synthetic inputs, not empirical validation."""
import json
import numpy as np
import pandas as pd
from scipy import stats, optimize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.input_data import ROOT, rates, CONDITIONS

def main():
    out = ROOT / 'results/01_distribution_analysis'
    out.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(ROOT / 'data/raw_single_session.csv')
    a = d.arrival_s.to_numpy()
    s = d.service_s.to_numpy()
    r = rates()
    cum = np.r_[0, np.cumsum(r)]  # Intensitas kumulatif
    idx = np.minimum((a // 60).astype(int), 149)
    z = cum[idx] + r[idx] * (a - idx * 60) / 60
    gaps = np.diff(z, prepend=0)  # Selang terskala
    counts = np.histogram(a, bins=np.arange(151) * 60)[0]
    mu, sd, lo, hi = CONDITIONS['sedang']

    def nll(p):
        m, v = p
        return -stats.truncnorm.logpdf(s, (lo - m) / v, (hi - m) / v, loc=m, scale=v).sum()
    fit = optimize.minimize(nll, [mu, sd], bounds=[(lo, hi), (0.1, 10)])  # Estimasi maksimum likelihood
    if not fit.success:
        raise RuntimeError(fit.message)
    fm, fs = map(float, fit.x)
    model = stats.truncnorm((lo - fm) / fs, (hi - fm) / fs, loc=fm, scale=fs)
    rows = []  # Bandingkan kandidat distribusi
    for name, dist, k in [
        ('Truncated normal (known bounds)', model, 2),
        ('Gamma', stats.gamma(*stats.gamma.fit(s, floc=0)), 2),
        ('Normal', stats.norm(*stats.norm.fit(s)), 2),
        ('Exponential', stats.expon(scale=s.mean()), 1)
    ]:
        rows.append(dict(
            distribution=name,
            KS_D=stats.kstest(s, dist.cdf).statistic,
            AIC=2 * k - 2 * dist.logpdf(s).sum()
        ))
    pd.DataFrame(rows).to_csv(out / 'service_candidate_fit.csv', index=False)
    pd.DataFrame({
        'interarrival_s': d.interarrival_s.iloc[1:].describe(),
        'service_s': d.service_s.describe()
    }).to_csv(out / 'descriptive.csv')
    pd.DataFrame({
        'minute_start': np.arange(-120, 30),
        'lambda_reference': r,
        'synthetic_count': counts
    }).to_csv(out / 'arrival_profile.csv', index=False)
    diagnostics = {
        'source': 'synthetic single session; fit is diagnostic only',
        'arrival_model': 'Poisson per minute, local Exponential gaps; lambda from Figure 12 Group 2',
        'expected_count': float(r.sum()),
        'observed_synthetic_count': len(s),
        'rescaled_gap_mean': float(gaps.mean()),
        'rescaled_gap_KS_D': float(stats.kstest(gaps, 'expon').statistic),
        'service_model': 'truncated normal',
        'service_generator': {'mu': mu, 'sigma': sd, 'min': lo, 'max': hi},
        'service_fit': {'mu': fm, 'sigma': fs},
        'mc_parameter_policy': 'retain Figure 12 intensities and use fitted service parameters from synthetic sample; not empirical evidence',
        'note': 'KS D descriptive only; no ordinary p-value for fitted parameters or finite-window censored arrival process.'
    }
    (ROOT / 'data/distribution_parameters.json').write_text(json.dumps(diagnostics, indent=2), encoding='utf8')
    fig, ax = plt.subplots(2, 2, figsize=(11, 7))
    xx = np.linspace(0, max(gaps), 250)
    yy = np.linspace(lo, hi, 250)
    ax[0, 0].hist(gaps, bins=35, density=True, alpha=0.6, label='Synthetic rescaled gaps')
    ax[0, 0].plot(xx, stats.expon.pdf(xx), label='Exp(1)')
    ax[0, 0].legend()
    ax[0, 0].set(title='Exponential: scaled gaps', xlabel='Integrated intensity')
    ax[0, 1].hist(s, bins=30, density=True, alpha=0.6, label='Synthetic')
    ax[0, 1].plot(yy, model.pdf(yy), label='Fitted truncated Normal')
    ax[0, 1].legend()
    ax[0, 1].set(title='Service duration', xlabel='Seconds')
    for a0, x, dist, title in [
        (ax[1, 0], gaps, stats.expon, 'Arrival rescaled CDF'),
        (ax[1, 1], s, model, 'Service CDF')
    ]:
        x = np.sort(x)
        a0.step(x, np.arange(1, len(x) + 1) / len(x), label='Synthetic ECDF')
        a0.plot(x, dist.cdf(x), label='Model CDF')
        a0.set_title(title)
        a0.legend()
    fig.tight_layout()
    fig.savefig(out / 'distribution_diagnostics.png', dpi=160)
    plt.close(fig)
    print(json.dumps(diagnostics, indent=2))
if __name__ == '__main__':
    main()
