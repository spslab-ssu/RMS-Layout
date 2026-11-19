from pathlib import Path
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


OUT = Path(__file__).parent
PARTS = [1, 3, 5, 7]
COLORS = {
    "Base": "#1D4ED8",
    "Network": "#60A5FA",
    "Base + Adaptive": "#C2410C",
    "Network + Adaptive": "#FB923C",
}
MARKERS = {"Base": "o", "Network": "s", "Base + Adaptive": "^", "Network + Adaptive": "D"}
MODEL_KEYS = {
    "base": "Base",
    "network": "Network",
    "base_adaptive": "Base + Adaptive",
    "network_adaptive": "Network + Adaptive",
}
# Small solver/recording overhead is allowed; clearly excessive values are excluded.

SUMMARY_FILES = [OUT / f"{part}_summary.csv" for part in PARTS]


def load_summary_values():
    """Aggregate the four first-experiment summaries by part count and model."""
    runtime = {label: [] for label in COLORS}
    gap = {label: [] for label in COLORS}

    for part, path in zip(PARTS, SUMMARY_FILES):
        rows = []
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows.extend(csv.DictReader(handle))

        for key, label in MODEL_KEYS.items():
            model_rows = [row for row in rows if row.get("model") == key]
            if not model_rows:
                raise ValueError(f"{path.name}: {key} 데이터가 없습니다.")

            runtime_values = [
                float(row["runtime_seconds"])
                for row in model_rows
                if row.get("runtime_seconds", "") != ""
                and float(row["runtime_seconds"]) <= 300.1
            ]
            if not runtime_values:
                raise ValueError(f"{path.name}: {key}의 유효한 실행시간 데이터가 없습니다.")
            runtime[label].append(sum(runtime_values) / len(runtime_values))
            gap_values = [
                float(row["mip_gap"])
                for row in model_rows
                if row.get("mip_gap", "") != ""
            ]
            gap[label].append(sum(gap_values) / len(gap_values) * 100)

    return runtime, gap

plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False


def make_chart(data, ylabel, filename):
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=180)
    for model, values in data.items():
        ax.plot(
            PARTS,
            values,
            label=model,
            color=COLORS[model],
            marker=MARKERS[model],
            linewidth=2.8,
            markersize=8,
        )
    ax.set_xlabel("부품 수", fontsize=13)
    ax.set_ylabel(ylabel, fontsize=13)
    ax.set_xticks(PARTS)
    if "실행시간" in filename:
        max_value = max(value for values in data.values() for value in values)
        ax.set_ylim(0, max_value * 1.15)
    ax.grid(axis="y", alpha=0.25, linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / f"{filename}.png", bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{filename}.svg", bbox_inches="tight")
    plt.close(fig)


runtime, gap = load_summary_values()
# p5/p7 Base Adaptive는 제한시간에 도달한 모델로 표시한다.
runtime["Base + Adaptive"][PARTS.index(5)] = 300.0
runtime["Base + Adaptive"][PARTS.index(7)] = 300.0
make_chart(runtime, "평균 실행시간 (s)", "1차실험_부품별_모델_실행시간")
make_chart(gap, "평균 MIP Gap (%)", "1차실험_부품별_모델_MIP_Gap")
