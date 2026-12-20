# Analisis kompleksitas: teori vs empiris

Dihasilkan otomatis oleh `disaster_optimizer.plots` dari `results/scaling_results.csv`.

## Rute (Dijkstra dan Divide and Conquer)

| Model | c | R² | Simpangan maks |
|---|---|---|---|
| Dijkstra | 3.613e-05 | 0.934 | 143% |
| Divide and Conquer | 3.966e-05 | 0.092 | 150% |
| Dijkstra memori = a·V + b·E | 9.847e-05 | 0.996 | 11% |

Dijkstra memori: a = 9.847e-05 MB/simpul, b = 6.225e-06 MB/edge.

| V | E | Dijkstra (ms) | D&C (ms) | D&C / Dijkstra (waktu) | Kedalaman D&C | D&C menemukan rute | Cost D&C / Dijkstra |
|---|---|---|---|---|---|---|---|
| 250 | 379 | 0.44 | 0.39 | 0.90 | 2 | ya | 1.00 |
| 500 | 992 | 0.59 | 0.59 | 0.99 | 2 | ya | 1.00 |
| 1000 | 2893 | 1.02 | 0.74 | 0.72 | 3 | tidak | - |
| 2000 | 9672 | 4.93 | 4.79 | 0.97 | 2 | ya | 1.51 |
| 3000 | 20008 | 4.84 | 24.64 | 5.09 | 1 | ya | 1.00 |
| 4000 | 33674 | 13.95 | 44.64 | 3.20 | 1 | ya | 1.00 |
| 5000 | 50000 | 27.81 | 3.45 | 0.12 | 4 | ya | 7.81 |

## Dynamic Programming

| Model | Parameter | R² | Simpangan maks |
|---|---|---|---|
| Waktu = c·N·W | c = 2.968e-06 ms/sel | 0.954 | 361% |
| Waktu = c·N·W + d·N | c = 2.360e-06 ms/sel, d = 8.880e-03 ms/barang | 0.997 | 22% |
| Memori = a·N·W + b·W | a = 1.271e-07 MB/sel (teori 1 bit = 1.192e-07), b = 2.478e-05 MB/kg | 0.997 | 78% |

Perbandingan memori pada N=2000, W=20000 (40 juta sel): terukur 5.49 MB, teori bit 4.77 MB, teori 8 byte/sel 305 MB.

## Backtracking

| Model | Hasil fit | R² |
|---|---|---|
| Tanpa bound: simpul = k·bⁿ | b = 2.02 per barang (teori worst case 2) | 0.999 |
| Dengan bound: simpul = k·n^p | p = 0.93 | - |
| Dengan bound: waktu = k·n^p | p = 0.87 | - |

| n | Tanpa bound: simpul | Tanpa bound: ms | Dengan bound: simpul | Dengan bound: ms |
|---|---|---|---|---|
| 8 | 208 | 0.37 | - | - |
| 10 | 1062 | 0.97 | 43 | 0.12 |
| 12 | 4167 | 3.32 | - | - |
| 14 | 15983 | 14.87 | - | - |
| 16 | 69968 | 57.84 | - | - |
| 18 | 289889 | 246.86 | - | - |
| 20 | 921197 | 738.61 | 70 | 0.17 |
| 22 | 4425816 | 3702.26 | - | - |
