# Project UAS — Manajemen antrean stadion, Figure 12 Group 2

## Jalankan (Windows PowerShell)
Disarankan Python 3.11–3.13 64-bit. Ekstrak ZIP, buka folder project yang berisi `run_all.py`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_all.py
```

Default 10.000 replikasi per skenario. Untuk demo cepat (menimpa hasil dalam folder results, gunakan salinan project): `python run_all.py --reps 100`.

Atau jalankan satu per satu:

1. `python 01_extract_data.py` — digitasi semi-otomatis Figure 12 (150 interval).
2. `python 02_generate_raw_data.py` — data mentah sintetis satu sesi tanpa kolom seed/replikasi.
3. `python 03_distribution_analysis.py` — statistik, PDF/CDF, perbandingan AIC dan KS D, parameter input MC.
4. `python 04_des_baseline.py` — DES S1 dengan input tetap; identifikasi penonton menunggu >=180 s.
5. `python 05_des_scenarios.py` — semua skenario dengan input tetap yang sama.
6. `python 06_monte_carlo.py --reps 10000` — input acak baru per replikasi, sama antar skenario.
7. `python 07_result_analysis.py` — ringkasan, konvergensi kumulatif 100/1.000/10.000, histogram dan rekomendasi.
8. `python 08_sensitivity.py --reps 10000` — analisis sensitivitas tiga kondisi pelayanan.

Untuk Python dari virtual environment tanpa aktivasi, ganti `python` dengan `.\.venv\Scripts\python.exe`.

## Parameter dan sumber
Paper Serra-Burriel et al. (2024), *When are they coming? Understanding and forecasting the timeline of arrivals at the FC Barcelona stadium on match days*, DOI 10.1007/s10994-023-06499-3, Figure 12 (halaman PDF 20, jurnal 2784). Data individu asli privat. Kurva arus lewat turnstile dipakai sebagai proksi arus datang sebelum antrean; tidak identik dengan kedatangan nyata. Group 2 representatif: ekspektasi 1027,999 penonton per sesi, 150 menit dari -120 hingga +30 relatif kickoff. Tidak dinormalisasi ke 1000. Digitasi terbatas resolusi grafik dan overlap warna.

Satu gate hipotetis, empat turnstile fisik, satu petugas per turnstile aktif. Awal kosong; semua server aktif tetap selama sesi; semua penonton diselesaikan meskipun melewati akhir kedatangan. Tiket valid, tidak ada abandon, gangguan alat, perpindahan jalur atau pemeriksaan keamanan terpisah yang dimodelkan. FCFS global untuk antrean tunggal; FCFS per jalur untuk antrean terpisah dengan pemilihan okupansi terkecil (termasuk sedang dilayani), seri acak independen tanpa melihat durasi pelayanan masa depan.

| Skenario | Petugas | Antrean |
|---|---:|---|
| S1 baseline hipotetis | 2 | Terpisah |
| S2 | 3 | Terpisah |
| S3 | 4 | Terpisah |
| S4 | 2 | Tunggal |
| S5 | 3 | Tunggal |
| S6 | 4 | Tunggal |

## Distribusi dan pembangkitan
Data referensi adalah laju per menit, bukan sampel individu. Jumlah tiap menit mengikuti Poisson(lambda); waktu individu dibangkitkan dengan selang Eksponensial lokal sampai batas menit. Selang global tidak berdistribusi eksponensial homogen. Time rescaling memakai integral lambda; KS D deskriptif terhadap Exp(1), tanpa klaim p-value standar. Pelayanan satu sesi berasal dari asumsi Normal terpotong mu=9 s, sigma=2 s, batas 5–15 s. Fitting data sintetis hanya diagnostik generator, bukan validasi lapangan; AIC/KS D dibandingkan dengan kandidat Gamma, Lognormal, Eksponensial. Monte Carlo menggunakan profil laju asli dan estimasi fitted truncated Normal dari satu sesi sintetis (mu=8.998252, sigma=1.969628). Karena fitting ini, hasil MC berbeda dari versi sebelumnya. Analisis sensitivitas baru disimpan terpisah dari hasil utama.

Seed internal 42 untuk data satu sesi; seed 42–10041 untuk Monte Carlo, disimpan pada tabel eksperimen, bukan tabel mentah. Stream kedatangan, pelayanan dan tie routing terpisah. MC menggunakan implementasi dipercepat Numba dengan uji kesetaraan hasil terhadap DES pada enam skenario; sampling MC tidak harus identik dengan dataset satu sesi meski seed awal sama. Tidak ada validasi empiris.

## Evaluasi dan hasil
Threshold 180 detik: gagal jika Wq >= 180 s, sukses jika Wq < 180 s. Target mean wait <180 s dan pooled service level >=95%; pilih petugas paling sedikit lalu mean wait terkecil. Target penelitian, bukan standar stadion. `session_success_pct` mengukur proporsi sesi yang memenuhi kedua target, berbeda dari service level individual. CI mean wait antarreplikasi: 1.96 * SD / sqrt(R). P95 dan maksimum antrean ringkasan adalah rerata antarreplikasi. Nol pelanggaran teramati bukan bukti risiko nol.

- `data/raw_single_session.csv`: 1030 penonton, empat kolom.
- `results/01_distribution_analysis`: deskriptif, diagnosis distribusi, grafik.
- `results/02_des_baseline`: detail S1, histogram dan grafik threshold.
- `results/03_des_scenarios`: detail semua skenario dan panjang antrean.
- `results/04_monte_carlo/replications.csv`: 60.000 eksperimen; histogram agregat per skenario.
- `results/05_final_analysis`: summary.csv, convergence.csv, rekomendasi dan grafik.

Baseline DES: 415/1030 penonton >=180 s; service level 65,83%, mean wait 159,44 s. MC 10.000 per skenario merekomendasikan S5 (3 petugas, antrean tunggal); S6 tercepat tetapi membutuhkan 4 petugas. Hasil hanya berlaku di bawah asumsi model.

## Verifikasi dan pertanggungjawaban
Python, NumPy, pandas, SciPy, Matplotlib, Pillow, Numba. Bantuan ChatGPT untuk implementasi dan dokumentasi. Anggota kelompok wajib memeriksa dan memahami kode. Eksekusi 60.000 eksperimen selesai dan tahap analisis dijalankan sampai grafik lengkap. Tidak ada klaim optimasi biaya atau kondisi aktual Camp Nou.

## Analisis sensitivitas
`python 08_sensitivity.py --reps 10000` menjalankan 180.000 eksperimen tambahan (3 kondisi x 6 skenario x 10.000). Hasil utama 60.000 eksperimen tetap terpisah. Kondisi sensitivitas menggunakan parameter asumsi nominal: cepat (6,2,2,12), sedang (9,2,5,15), lambat (12,3,5,22), dalam detik (mu,sigma,min,max). Kondisi sedang sensitivitas tidak identik dengan hasil utama yang memakai parameter fitting sintetis. Seed kedatangan dan routing sama lintas kondisi; hasil sampling pelayanan memakai seed sama. Target tetap 180 detik dan service level 95%. Untuk demo sensitivitas gunakan --reps 100; akan menimpa hasil sensitivitas saja.

Hasil paket: 60.000 eksperimen utama dan 180.000 eksperimen sensitivitas telah tersedia (total 240.000). Verifikasi: 10.000 baris per skenario/kondisi, 18 kombinasi sensitivitas, jumlah kedatangan identik lintas kondisi untuk setiap pasangan replikasi dan skenario. Rekomendasi cepat S4, sedang S5, lambat S6; S6 memenuhi target pada ketiga kondisi yang diuji. Rekomendasi robust memilih petugas minimum yang memenuhi target pada semua kondisi, lalu rata-rata tunggu terkecil pada kondisi sedang. File ringkasan dan grafik ada di `results/06_sensitivity/`. Jalankan tahap 08 saja jika hasil utama tidak perlu dihitung ulang.
