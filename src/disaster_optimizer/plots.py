# Grafik dan analisis teoritis vs empiris.
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

MB = 1024 * 1024


def load_rows(path):
    rows = []

    with open(path, newline="", encoding="utf-8") as file:
        for raw in csv.DictReader(file):
            row = {}
            for key, value in raw.items():
                if value == "":
                    row[key] = None
                elif key in ("group", "algorithm"):
                    row[key] = value
                elif value in ("True", "False"):
                    row[key] = value == "True"
                else:
                    row[key] = float(value)
            rows.append(row)

    return rows


def pick(rows, group, algorithm=None, **conditions):
    selected = [
        r for r in rows
        if r["group"] == group
        and (algorithm is None or r["algorithm"] == algorithm)
        and all(r.get(k) == v for k, v in conditions.items())
    ]
    return selected


def fit_through_origin(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    c = float(np.sum(x * y) / np.sum(x * x))
    return c, r_squared(y, c * x)


def fit_two_terms(x1, x2, y):
    design = np.column_stack([x1, x2]).astype(float)
    (a, b), *_ = np.linalg.lstsq(design, np.asarray(y, dtype=float), rcond=None)
    predicted = design @ np.array([a, b])
    return float(a), float(b), predicted, r_squared(y, predicted)


def r_squared(y, predicted):
    y = np.asarray(y, dtype=float)
    ss_res = float(np.sum((y - predicted) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")


def max_deviation_pct(y, predicted):
    y = np.asarray(y, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    return float(np.max(np.abs(y - predicted) / predicted) * 100)


def plot_routing(rows, output_dir, report):
    dijkstra = pick(rows, "routing", "Dijkstra")
    dc_all = pick(rows, "routing", "Divide and Conquer")
    dc = [r for r in dc_all if r["found"]]

    def x_model(r):
        return (r["nodes"] + r["edges"]) * math.log2(r["nodes"])

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))

    ax = axes[0]
    results = {}

    x_d = [x_model(r) for r in dijkstra]
    y_d = [r["time_median_ms"] for r in dijkstra]
    c, r2 = fit_through_origin(x_d, y_d)
    results["Dijkstra"] = (c, r2, max_deviation_pct(y_d, c * np.array(x_d)))

    ax.scatter(x_d, y_d, color="tab:blue", label="Dijkstra (terukur)",
               zorder=3)
    grid = np.linspace(0, max(x_d) * 1.05, 50)
    ax.plot(grid, c * grid, "--", color="tab:blue",
            label=f"teori c·(V+E)·log₂V, R²={r2:.3f}")

    # D&C: dibedakan menurut kedalaman rekursi saat jalur terpecah
    markers = {1: "o", 2: "s", 3: "^", 4: "D"}
    for depth in sorted({int(r["recursion_depth"]) for r in dc}):
        group = [r for r in dc if int(r["recursion_depth"]) == depth]
        ax.scatter(
            [x_model(r) for r in group],
            [r["time_median_ms"] for r in group],
            color="tab:orange", marker=markers.get(depth, "o"),
            label=f"D&C (terukur), kedalaman {depth}", zorder=3,
        )

    for r in dc_all:
        if not r["found"]:
            ax.scatter([x_model(r)], [r["time_median_ms"]], marker="x",
                       color="gray", zorder=3, label="D&C gagal (tidak ada rute)")

    # Fit D&C (hanya untuk tabel ringkasan)
    x_q = [x_model(r) for r in dc]
    y_q = [r["time_median_ms"] for r in dc]
    c_q, r2_q = fit_through_origin(x_q, y_q)
    results["Divide and Conquer"] = (
        c_q, r2_q, max_deviation_pct(y_q, c_q * np.array(x_q))
    )

    ax.set_xlabel("(V + E) · log₂ V")
    ax.set_ylabel("Waktu median (ms)")
    ax.set_title("Rute: waktu vs model teoretis O((V+E) log V)")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)

    ax = axes[1]
    v = np.array([r["nodes"] for r in dijkstra], dtype=float)
    e = np.array([r["edges"] for r in dijkstra], dtype=float)
    y = np.array([r["memory_peak_mb"] for r in dijkstra])
    a_v, b_e, predicted, r2 = fit_two_terms(v, e, y)
    results["Dijkstra memori = a·V + b·E"] = (
        a_v, r2, max_deviation_pct(y, predicted)
    )

    order = np.argsort(v + e)
    ax.plot((v + e)[order], y[order], "o-", color="tab:blue",
            label="Dijkstra (terukur)")
    ax.plot((v + e)[order], predicted[order], "x--", color="tab:blue",
            label=f"teori a·V + b·E, R²={r2:.3f}")
    ax.scatter(
        [r["nodes"] + r["edges"] for r in dc],
        [r["memory_peak_mb"] for r in dc],
        color="tab:orange", label="D&C (terukur)", zorder=3,
    )
    ax.set_xlabel("V + E")
    ax.set_ylabel("Peak memory (MB)")
    ax.set_title("Rute: memori vs O(V+E)")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_dir / "grafik_rute.png", dpi=150)
    plt.close(fig)

    report.append("## Rute (Dijkstra dan Divide and Conquer)\n")
    report.append("| Model | c | R² | Simpangan maks |")
    report.append("|---|---|---|---|")
    for name, (c, r2, dev) in results.items():
        report.append(f"| {name} | {c:.3e} | {r2:.3f} | {dev:.0f}% |")
    report.append("")
    report.append(f"Dijkstra memori: a = {a_v:.3e} MB/simpul, "
                  f"b = {b_e:.3e} MB/edge.")
    report.append("")
    report.append("| V | E | Dijkstra (ms) | D&C (ms) | D&C / Dijkstra (waktu) | "
                  "Kedalaman D&C | D&C menemukan rute | Cost D&C / Dijkstra |")
    report.append("|---|---|---|---|---|---|---|---|")
    for d, q in zip(dijkstra, dc_all):
        ratio = (
            f"{q['objective_value'] / d['objective_value']:.2f}"
            if q["found"] else "-"
        )
        report.append(
            f"| {int(d['nodes'])} | {int(d['edges'])} | "
            f"{d['time_median_ms']:.2f} | {q['time_median_ms']:.2f} | "
            f"{q['time_median_ms'] / d['time_median_ms']:.2f} | "
            f"{int(q['recursion_depth'])} | "
            f"{'ya' if q['found'] else 'tidak'} | {ratio} |"
        )
    report.append("")


def plot_dp(rows, output_dir, report):
    data = pick(rows, "dp")
    x = np.array([r["n_items"] * r["capacity"] for r in data], dtype=float)
    t = np.array([r["time_median_ms"] for r in data])
    m = np.array([r["memory_peak_mb"] for r in data])
    w = np.array([r["capacity"] for r in data], dtype=float)

    c_time, r2_time = fit_through_origin(x, t)

    n_items = np.array([r["n_items"] for r in data], dtype=float)
    c2, d2, pred_time2, r2_time2 = fit_two_terms(x, n_items, t)

    # Memori: a * (n*W) + b * W  (tabel bit + satu baris nilai DP)
    design = np.column_stack([x, w])
    (a, b), *_ = np.linalg.lstsq(design, m, rcond=None)
    predicted_mem = design @ np.array([a, b])
    r2_mem = r_squared(m, predicted_mem)

    a_theory = (1 / 8) / MB       # 1 bit per sel, dalam MB
    a_old = 8 / MB                # 8 byte per sel (list Python, versi lama)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))

    ax = axes[0]
    ax.scatter(x / 1e6, t, color="tab:green", label="terukur", zorder=3)
    grid = np.linspace(0, x.max() * 1.05, 50)
    ax.plot(grid / 1e6, c_time * grid, "--", color="tab:green",
            label=f"teori c·N·W, R²={r2_time:.3f}")
    ax.scatter(x / 1e6, pred_time2, marker="x", color="black", zorder=4,
               label=f"teori + biaya per barang c·N·W + d·N, R²={r2_time2:.3f}")
    ax.set_xlabel("N × W (juta sel tabel)")
    ax.set_ylabel("Waktu median (ms)")
    ax.set_title("Dynamic Programming: waktu vs O(N·W)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax.scatter(x / 1e6, m, color="tab:green", label="terukur", zorder=3)
    ax.plot(grid / 1e6, a_theory * grid, "--", color="tab:green",
            label="teori 1 bit/sel (N·W/8)")
    ax.plot(grid / 1e6, a_old * grid, ":", color="tab:red",
            label="teori 8 byte/sel (versi list lama)")
    ax.set_xlabel("N × W (juta sel tabel)")
    ax.set_ylabel("Peak memory (MB)")
    ax.set_title("Dynamic Programming: memori vs O(N·W)")
    ax.axhline(64, color="gray", linestyle="-.", linewidth=0.8)
    ax.annotate("batas HP 64 MB", (0, 64), textcoords="offset points",
                xytext=(4, 3), fontsize=7, color="gray")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_dir / "grafik_dp.png", dpi=150)
    plt.close(fig)

    report.append("## Dynamic Programming\n")
    report.append("| Model | Parameter | R² | Simpangan maks |")
    report.append("|---|---|---|---|")
    report.append(
        f"| Waktu = c·N·W | c = {c_time:.3e} ms/sel | {r2_time:.3f} | "
        f"{max_deviation_pct(t, c_time * x):.0f}% |"
    )
    report.append(
        f"| Waktu = c·N·W + d·N | c = {c2:.3e} ms/sel, d = {d2:.3e} ms/barang | "
        f"{r2_time2:.3f} | {max_deviation_pct(t, pred_time2):.0f}% |"
    )
    report.append(
        f"| Memori = a·N·W + b·W | a = {a:.3e} MB/sel "
        f"(teori 1 bit = {a_theory:.3e}), b = {b:.3e} MB/kg | "
        f"{r2_mem:.3f} | {max_deviation_pct(m, predicted_mem):.0f}% |"
    )
    report.append("")
    report.append(
        f"Perbandingan memori pada N=2000, W=20000 (40 juta sel): "
        f"terukur {m[x.argmax()]:.2f} MB, teori bit {a_theory * x.max():.2f} MB, "
        f"teori 8 byte/sel {a_old * x.max():.0f} MB.\n"
    )


def plot_backtracking(rows, output_dir, report):
    no_bound = pick(rows, "backtracking", "Backtracking tanpa bound")
    bound = pick(rows, "backtracking", "Backtracking dengan bound")

    n_nb = np.array([r["n_items"] for r in no_bound], dtype=float)
    nodes_nb = np.array([r["nodes_visited"] for r in no_bound])
    time_nb = np.array([r["time_median_ms"] for r in no_bound])

    n_b = np.array([r["n_items"] for r in bound], dtype=float)
    nodes_b = np.array([r["nodes_visited"] for r in bound])
    time_b = np.array([r["time_median_ms"] for r in bound])

    # Pertumbuhan eksponensial: ln(node) = ln(k) + n * ln(base)
    slope, intercept = np.polyfit(n_nb, np.log(nodes_nb), 1)
    base = math.exp(slope)
    r2_exp = r_squared(np.log(nodes_nb), slope * n_nb + intercept)

    # Dengan bound: model pangkat  node = k * n^p  (regresi log-log)
    p_nodes, ln_k = np.polyfit(np.log(n_b), np.log(nodes_b), 1)
    p_time, ln_kt = np.polyfit(np.log(n_b), np.log(time_b), 1)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))

    ax = axes[0]
    ax.semilogy(n_nb, nodes_nb, "o-", color="tab:red",
                label="tanpa bound (terukur)")
    grid = np.linspace(n_nb.min(), n_nb.max(), 50)
    ax.semilogy(grid, np.exp(intercept) * base ** grid, "--",
                color="tab:red", label=f"fit ~ {base:.2f}ⁿ, R²={r2_exp:.3f}")
    ax.semilogy(grid, nodes_nb[0] * 2 ** (grid - n_nb[0]), ":",
                color="gray", label="referensi teori 2ⁿ")
    ax.semilogy(n_b, nodes_b, "s-", color="tab:purple",
                label="dengan bound (terukur)")
    ax.set_xlabel("Jumlah barang (n)")
    ax.set_ylabel("Simpul pencarian yang dikunjungi")
    ax.set_title("Backtracking: simpul dikunjungi vs n")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, which="both")

    ax = axes[1]
    ax.loglog(n_b, time_b, "s-", color="tab:purple",
              label=f"dengan bound, kemiringan ≈ {p_time:.2f}")
    ax.loglog(n_nb, time_nb, "o-", color="tab:red", label="tanpa bound")
    ax.axhline(500, color="gray", linestyle="-.", linewidth=0.8)
    ax.annotate("batas HP 500 ms", (n_nb.min(), 500),
                textcoords="offset points", xytext=(4, 3),
                fontsize=7, color="gray")
    ax.set_xlabel("Jumlah barang (n)")
    ax.set_ylabel("Waktu (ms)")
    ax.set_title("Backtracking: waktu vs n (skala log-log)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, which="both")

    fig.tight_layout()
    fig.savefig(output_dir / "grafik_backtracking.png", dpi=150)
    plt.close(fig)

    report.append("## Backtracking\n")
    report.append("| Model | Hasil fit | R² |")
    report.append("|---|---|---|")
    report.append(
        f"| Tanpa bound: simpul = k·bⁿ | b = {base:.2f} per barang "
        f"(teori worst case 2) | {r2_exp:.3f} |"
    )
    report.append(
        f"| Dengan bound: simpul = k·n^p | p = {p_nodes:.2f} | - |"
    )
    report.append(
        f"| Dengan bound: waktu = k·n^p | p = {p_time:.2f} | - |"
    )
    report.append("")
    report.append("| n | Tanpa bound: simpul | Tanpa bound: ms | "
                  "Dengan bound: simpul | Dengan bound: ms |")
    report.append("|---|---|---|---|---|")
    for r in no_bound:
        n = r["n_items"]
        b_row = next((q for q in bound if q["n_items"] == n), None)
        report.append(
            f"| {int(n)} | {int(r['nodes_visited'])} | "
            f"{r['time_median_ms']:.2f} | "
            + (f"{int(b_row['nodes_visited'])} | {b_row['time_median_ms']:.2f} |"
               if b_row else "- | - |")
        )
    report.append("")


def make_plots():
    project_root = Path(__file__).resolve().parents[2]
    results_dir = project_root / "results"
    rows = load_rows(results_dir / "scaling_results.csv")

    report = ["# Analisis kompleksitas: teori vs empiris\n",
              "Dihasilkan otomatis oleh `disaster_optimizer.plots` dari "
              "`results/scaling_results.csv`.\n"]

    plot_routing(rows, results_dir, report)
    plot_dp(rows, results_dir, report)
    plot_backtracking(rows, results_dir, report)

    output = results_dir / "analisis_kompleksitas.md"
    output.write_text("\n".join(report), encoding="utf-8")

    print("Grafik disimpan di:")
    for name in ("grafik_rute.png", "grafik_dp.png", "grafik_backtracking.png"):
        print(f"  {results_dir / name}")
    print(f"Ringkasan: {output}")


if __name__ == "__main__":
    make_plots()