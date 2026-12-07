import numpy as np
import pandas as pd
from PIL import Image
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
out = root / 'data'

im = np.array(
    Image.open(root / 'references/figure12.png').convert('RGB')
).astype(float)

# Titik panduan waktu
T = np.array([
    -120, -100, -90, -85, -80, -75, -70, -60,
    -50, -40, -30, -20, -10, -8, -5, 0,
    5, 10, 15, 20, 25, 30
])

# Titik panduan piksel Y setiap kelompok
Y = np.array([
    [333, 333, 328, 282, 237, 251, 261, 239,
     217, 195, 151, 111, 74, 69, 76, 143,
     221, 279, 310, 323, 328, 329],  # Group 1

    [333, 333, 330, 304, 273, 281, 289, 277,
     254, 233, 201, 167, 121, 118, 126, 186,
     247, 294, 316, 325, 328, 329],  # Group 2

    [334, 334, 333, 315, 290, 297, 304, 293,
     278, 265, 235, 205, 173, 170, 175, 214,
     264, 305, 323, 329, 331, 332],  # Group 3

    [335, 335, 334, 323, 306, 310, 314, 310,
     300, 291, 270, 247, 222, 221, 226, 259,
     290, 316, 327, 331, 333, 333],  # Group 4

    [335, 335, 335, 330, 317, 321, 323, 320,
     314, 311, 305, 296, 285, 284, 286, 298,
     315, 327, 333, 334, 335, 335]   # Group 5
])

# Warna referensi digitasi
colors = np.array([
    im[69, 1059],
    im[118, 1059],
    im[170, 1059],
    im[221, 1059],
    im[284, 1059]
])

plot_colors = [
    '#333333',  # Hitam
    '#80B1D3',  # Biru muda
    '#BC80BD',  # Ungu
    '#B3DE69',  # Hijau muda
    '#FB8072'   # Merah koral
]

minutes = np.arange(-120, 31)
vals = []

# Proses digitasi
for j in range(5):
    line = []

    for t in minutes:
        x = int(round(30 + (t + 120) * 9.205))
        x = np.clip(x, 39, 1408)

        gy = np.interp(t, T, Y[j])  # Interpolasi panduan
        lo = max(2, int(gy - 15))
        hi = min(341, int(gy + 16))

        patch = im[lo:hi, x-2:x+3]
        dist = np.linalg.norm(patch - colors[j], axis=2)

        score = (
            np.median(dist, axis=1)
            + 0.8 * np.abs(np.arange(lo, hi) - gy)
        )

        k = np.argmin(score)  # Skor minimum
        y = lo + k

        if np.median(dist[k]) > 65:
            y = gy

        line.append(max(0, (336.5 - y) / 10.8667))

    vals.append(line)

# Penyimpanan hasil digitasi
df = pd.DataFrame({
    'minute': minutes,
    **{f'group_{i+1}': np.round(v, 3)
       for i, v in enumerate(vals)}
})

df.to_csv(out / 'figure12_digitasi.csv', index=False)

# Perhitungan laju per menit (trapesium)
rates = (
    df.iloc[:-1, 1:].to_numpy()
    + df.iloc[1:, 1:].to_numpy()
) / 2

r = pd.DataFrame({
    'minute_start': minutes[:-1],
    **{f'group_{i+1}_lambda': rates[:, i]
       for i in range(5)}
})

r.to_csv(out / 'figure12_laju_per_menit.csv', index=False)

print('Sum  :', rates.sum(axis=0))
print('Peak :', rates.max(axis=0))
print('Time :', minutes[rates.argmax(axis=0)])

# Grafik verifikasi digitasi
plt.figure(figsize=(10, 4))
plt.imshow(im.astype('uint8'))

x = 30 + (minutes + 120) * 9.205

for v in vals:
    plt.plot(x, 336.5 - np.array(v) * 10.8667,
             ls='--', lw=1)

plt.xlim(0, 1417)
plt.ylim(369, 0)
plt.axis('off')
plt.tight_layout()

plt.savefig(
    root / 'references/figure12_verifikasi_digitasi.png',
    dpi=180
)
plt.close()

# Grafik hasil digitasi
plt.figure(figsize=(10, 4))

for i in range(5):
    plt.plot(
        df['minute'],
        df[f'group_{i+1}'],
        color=plot_colors[i],
        lw=2.5 if i == 1 else 1.2,
        label=f'Group {i+1}'
    )

plt.axvline(0, color='black', ls=':')
plt.xlabel('Menit relatif kickoff')
plt.ylabel('Orang/menit')
plt.title('Laju hasil digitasi lima kelompok gate')
plt.legend(ncol=5)
plt.tight_layout()
plt.savefig(out / 'figure12_grafik_digitasi.png', dpi=300)
plt.close()