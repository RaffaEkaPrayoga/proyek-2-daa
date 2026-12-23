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
    for name, group in data.items():
        checks = np.array([r["nodes_visited"] for r in group])
        t = np.array([r["time_median_ms"] for r in group])
        c, r2 = fit_through_origin(checks, t)
        report.append(f"| {name}: c·(pemeriksaan edge) | {c:.3e} | {r2:.3f} | "
                      f"{max_deviation_pct(t, c * checks):.0f}% |")
    report.append("")
    report.append("| V | E | Dijkstra ms | D&C ms | Cek edge Dijkstra | Cek edge D&C | "
                  "Kedalaman | Cost Dijkstra | Cost D&C |")
    report.append("|---|---|---|---|---|---|---|---|---|")
    for d, q in zip(data["Dijkstra"], dc):
        report.append(
            f"| {int(d['nodes'])} | {int(d['edges'])} | "
            f"{d['time_median_ms']:.2f} | {q['time_median_ms']:.2f} | "
            f"{int(d['nodes_visited'])} | "
            f"{int(q['nodes_visited'])} | "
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
    data = pick(rows, "dp", "Dynamic Programming")
    n = np.array([r["n_items"] for r in data], dtype=float)
    x = np.array([r["n_items"] * r["capacity"] for r in data], dtype=float)
    t = np.array([r["time_median_ms"] for r in data])
    m = np.array([r["memory_peak_mb"] for r in data])

    c, r2 = fit_through_origin(x, t)
    # Model dengan biaya tetap per barang: t = a·N + b·N·W
    matrix = np.column_stack([n, x])
    coef = np.linalg.lstsq(matrix, t, rcond=None)[0]
    r2_two = r_squared(t, matrix @ coef)
    memory_theory = np.array([
        4 * (r["n_items"] + 1) * (r["capacity"] + 1) / MB for r in data
    ])

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    grid = np.linspace(0, x.max(), 50)
    axes[0].scatter(x / 1e6, t, color="tab:red", label="terukur")
    axes[0].plot(grid / 1e6, c * grid, "--", color="tab:red",
                 label=f"c·N·W, R²={r2:.3f}")
    axes[1].scatter(x / 1e6, m, color="tab:red", label="terukur")
    axes[1].plot(grid / 1e6, 4 * grid / MB, "--", color="black",
                 label="teori 4·N·W byte")
    axes[1].axhline(64, color="gray", linestyle="-.", label="batas HP 64 MB")

    for ax, ylabel in zip(axes, ("Waktu median (ms)", "Peak memory (MB)")):
        ax.set_xlabel("N × W (juta sel)")
        ax.set_ylabel(ylabel)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_dir / "grafik_dp.png", dpi=150)
    plt.close(fig)

    report.append("## Dynamic Programming\n")
    report.append(f"- c·N·W: R² = {r2:.3f}, simpangan maks "
                  f"{max_deviation_pct(t, c * x):.0f}%")
    report.append(f"- a·N + b·N·W: R² = {r2_two:.3f}, a = {coef[0]:.3e}, "
                  f"b = {coef[1]:.3e}")
    report.append(f"- Selisih memori terukur vs teori maks: "
                  f"{np.abs(m - memory_theory).max():.2f} MB\n")
    report.append("| N | W | ms | MB |")
    report.append("|---|---|---|---|")
    for r in data:
        report.append(f"| {int(r['n_items'])} | {int(r['capacity'])} | "
                      f"{r['time_median_ms']:.1f} | "
                      f"{r['memory_peak_mb']:.2f} |")
    report.append("")


def plot_backtracking(rows, output_dir, report):
    data = pick(rows, "backtracking", "Backtracking")
    n = np.array([r["n_items"] for r in data], dtype=float)
    visited = np.array([r["nodes_visited"] for r in data])
    t = np.array([r["time_median_ms"] for r in data])

    slope, intercept = np.polyfit(n, np.log(visited), 1)
    base = math.exp(slope)
    r2 = r_squared(np.log(visited), slope * n + intercept)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    grid = np.linspace(n.min(), n.max(), 50)
    axes[0].semilogy(n, visited, "o-", color="tab:red", label="terukur")
    axes[0].semilogy(grid, np.exp(intercept) * base ** grid, "--",
                     label=f"fit ~ {base:.2f}ⁿ, R²={r2:.3f}")
    axes[0].semilogy(grid, visited[0] * 2 ** (grid - n[0]), ":",
                     color="gray", label="teori 2ⁿ")
    axes[0].set_ylabel("Simpul yang dikunjungi")
    axes[1].semilogy(n, t, "o-", color="tab:red", label="waktu terukur")
    for limit, name in ((500, "batas HP 500 ms"),
                        (10000, "batas Kantor 10 s")):
        axes[1].axhline(limit, color="gray", linestyle="-.", linewidth=0.8)
        axes[1].annotate(name, (n.min(), limit), textcoords="offset points",
                         xytext=(4, 3), fontsize=7, color="gray")
    axes[1].set_ylabel("Waktu (ms)")

    for ax in axes:
        ax.set_xlabel("Jumlah barang (n)")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3, which="both")

    fig.tight_layout()
    fig.savefig(output_dir / "grafik_backtracking.png", dpi=150)
    plt.close(fig)

    report.append("## Backtracking\n")
    report.append(f"- simpul = k·bⁿ: b = {base:.2f}, R² = {r2:.3f}\n")
    report.append("| n | W | simpul | ms |")
    report.append("|---|---|---|---|")
    for r in data:
        report.append(f"| {int(r['n_items'])} | {int(r['capacity'])} | "
                      f"{int(r['nodes_visited'])} | "
                      f"{r['time_median_ms']:.1f} |")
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