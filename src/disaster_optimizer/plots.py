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
    data = {
        name: pick(rows, "routing", name)
        for name in ("Dijkstra", "Divide and Conquer")
    }
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    report.append("## Rute\n")
    report.append("| Model | c (ms) | R² | Simpangan maks |")
    report.append("|---|---|---|---|")

    for (name, group), color in zip(data.items(), ("tab:blue", "tab:orange")):
        x = np.array([
            (r["nodes"] + r["edges"]) * math.log2(r["nodes"]) for r in group
        ])
        t = np.array([r["time_median_ms"] for r in group])
        c, r2 = fit_through_origin(x, t)
        axes[0].scatter(x, t, color=color, label=f"{name} terukur")
        axes[0].plot(x, c * x, "--", color=color,
                     label=f"c·(V+E)·log₂V, R²={r2:.3f}")
        report.append(f"| {name}: c·(V+E)·log₂V | {c:.3e} | {r2:.3f} | "
                      f"{max_deviation_pct(t, c * x):.0f}% |")
        axes[1].plot([r["nodes"] + r["edges"] for r in group],
                     [r["memory_peak_mb"] for r in group], "o-",
                     color=color, label=name)

    dc = data["Divide and Conquer"]
    checks = np.array([r["nodes_visited"] for r in dc])
    t = np.array([r["time_median_ms"] for r in dc])
    c, r2 = fit_through_origin(checks, t)
    report.append(f"| D&C: c·(pemeriksaan edge) | {c:.3e} | {r2:.3f} | "
                  f"{max_deviation_pct(t, c * checks):.0f}% |")
    report.append("")
    report.append("| V | E | Dijkstra ms | D&C ms | Cek edge D&C | Cek/E | "
                  "Kedalaman | Cost Dijkstra | Cost D&C |")
    report.append("|---|---|---|---|---|---|---|---|---|")
    for d, q in zip(data["Dijkstra"], dc):
        report.append(
            f"| {int(d['nodes'])} | {int(d['edges'])} | "
            f"{d['time_median_ms']:.2f} | {q['time_median_ms']:.2f} | "
            f"{int(q['nodes_visited'])} | "
            f"{q['nodes_visited'] / q['edges']:.2f} | "
            f"{int(q['recursion_depth'])} | {int(d['objective_value'])} | "
            f"{int(q['objective_value'])} |"
        )
    report.append("")

    for ax, xlabel, ylabel in (
        (axes[0], "(V+E)·log₂V", "Waktu median (ms)"),
        (axes[1], "V + E", "Peak memory (MB)"),
    ):
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.legend(fontsize=7)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_dir / "grafik_rute.png", dpi=150)
    plt.close(fig)


def plot_dp(rows, output_dir, report):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    report.append("## Dynamic Programming\n")
    report.append("| Versi | c (ms/sel) | R² waktu | Memori teori maks (MB) | "
                  "Memori terukur maks (MB) |")
    report.append("|---|---|---|---|---|")

    for name, color, bytes_per_cell in (
        ("DP tabel 2D", "tab:red", 4), ("DP hemat", "tab:green", 1 / 8),
    ):
        data = pick(rows, "dp", name)
        x = np.array([r["n_items"] * r["capacity"] for r in data])
        t = np.array([r["time_median_ms"] for r in data])
        m = np.array([r["memory_peak_mb"] for r in data])
        c, r2 = fit_through_origin(x, t)
        grid = np.linspace(0, x.max(), 50)
        axes[0].scatter(x / 1e6, t, color=color, label=f"{name} terukur")
        axes[0].plot(grid / 1e6, c * grid, "--", color=color,
                     label=f"c·N·W, R²={r2:.3f}")
        axes[1].scatter(x / 1e6, m, color=color, label=f"{name} terukur")
        axes[1].plot(grid / 1e6, grid * bytes_per_cell / MB, "--",
                     color=color, label=f"teori {name}")
        report.append(
            f"| {name} | {c:.3e} | {r2:.3f} | "
            f"{x.max() * bytes_per_cell / MB:.2f} | {m.max():.2f} |"
        )
    report.append("")

    axes[1].axhline(64, color="gray", linestyle="-.", label="batas HP 64 MB")
    for ax, ylabel in zip(axes, ("Waktu median (ms)", "Peak memory (MB)")):
        ax.set_xlabel("N × W (juta sel)")
        ax.set_ylabel(ylabel)
        ax.legend(fontsize=7)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_dir / "grafik_dp.png", dpi=150)
    plt.close(fig)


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