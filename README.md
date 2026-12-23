# Proyek 2 Desain Analisis Algoritma

```bash
pip install -e . pytest
python -m disaster_optimizer.main        # menu interaktif
python -m disaster_optimizer.benchmark   # pilih A untuk semua ukuran
python -m disaster_optimizer.scaling     # data multi-skala
python -m disaster_optimizer.plots       # grafik teori vs empiris
pytest
```

Empat algoritma:
- Rute: Divide and Conquer (belah koordinat x) dan Greedy (Dijkstra).
- Barang: Dynamic Programming tabel (N+1)x(W+1) dan Backtracking
  (ambil/tidak, pangkas jika berat > W, cek partner mandatory/forbidden).

Asumsi: jalur dua arah; tujuan = simpul dengan jumlah langkah terjauh dari 0.
