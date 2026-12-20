# Analisis kompleksitas: teori vs empiris

Dihasilkan otomatis oleh `disaster_optimizer.plots` dari `results/scaling_results.csv`.

## Rute (Dijkstra dan Divide and Conquer)

| Model | c | R² | Simpangan maks |
|---|---|---|---|
| Dijkstra | 5.818e-05 | 0.995 | 155% |
| Divide and Conquer | 3.780e-05 | 0.878 | 163% |
| Dijkstra memori = a·V + b·E | 1.164e-04 | 0.988 | 17% |

Dijkstra memori: a = 1.164e-04 MB/simpul, b = 4.667e-06 MB/edge.

| V | E | Dijkstra (ms) | D&C (ms) | D&C / Dijkstra (waktu) | Kedalaman D&C | D&C menemukan rute | Cost D&C / Dijkstra |
|---|---|---|---|---|---|---|---|
| 250 | 379 | 0.74 | 0.50 | 0.67 | 1 | ya | 1.00 |
| 500 | 992 | 1.28 | 0.58 | 0.45 | 2 | tidak | - |
| 1000 | 2893 | 3.33 | 3.79 | 1.14 | 1 | ya | 1.08 |
| 2000 | 9672 | 8.18 | 11.05 | 1.35 | 1 | ya | 1.00 |
| 3000 | 20008 | 16.49 | 10.09 | 0.61 | 2 | ya | 1.09 |
| 4000 | 33674 | 27.20 | 16.90 | 0.62 | 2 | ya | 1.19 |
| 5000 | 50000 | 38.06 | 24.31 | 0.64 | 2 | ya | 1.19 |

## Dynamic Programming

| Model | Parameter | R² | Simpangan maks |
|---|---|---|---|
| Waktu = c·N·W | c = 2.950e-06 ms/sel | 0.950 | 362% |
| Waktu = c·N·W + d·N | c = 2.315e-06 ms/sel, d = 9.277e-03 ms/barang | 1.000 | 18% |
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
| 8 | 208 | 0.52 | - | - |
| 10 | 1062 | 1.16 | 43 | 0.12 |
| 12 | 4167 | 3.69 | - | - |
| 14 | 15983 | 13.45 | - | - |
| 16 | 69968 | 58.31 | - | - |
| 18 | 289889 | 235.78 | - | - |
| 20 | 921197 | 736.28 | 70 | 0.16 |
| 22 | 4425816 | 3651.20 | - | - |
