# Proyek 2 Desain Analisis Algoritma

```bash
pip install -e . pytest
python -m disaster_optimizer.main        # menu interaktif
python -m disaster_optimizer.benchmark   # pilih A untuk semua ukuran
python -m disaster_optimizer.scaling     # data multi-skala
python -m disaster_optimizer.plots       # grafik teori vs empiris
pytest
```

- Rute: Greedy (Dijkstra) dan Divide and Conquer murni (belah koordinat x).
  `divide_conquer_hybrid.py` (memakai Dijkstra) hanya pembanding.
- Barang: DP tabel (N+1)x(W+1) dan Backtracking; DP hemat dan pruning bound
  adalah tambahan.
- Asumsi: jalur dua arah; tujuan = simpul dengan jumlah langkah terjauh dari 0.
