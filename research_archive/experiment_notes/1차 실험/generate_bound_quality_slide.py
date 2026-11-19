"""Create compact first-experiment charts and a presentation slide mockup.

The source summaries do not contain a root LP relaxation bound.  Therefore
the bound chart intentionally uses the normalized final Best Bound Gap.
"""

from pathlib import Path
import glob

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import pandas as pd


HERE = Path(__file__).resolve().parent
SUMMARY_FILES = sorted(HERE.glob("*_summary.csv"))
OUT = HERE

plt.rcParams.update({
    "font.family": ["AppleGothic", "Arial", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "font.size": 10,
})

MODEL_ORDER = ["base", "base_adaptive", "network", "network_adaptive"]
MODEL_LABELS = {
    "base": "Base",
    "base_adaptive": "Base + Adaptive",
    "network": "Network",
    "network_adaptive": "Network + Adaptive",
}
COLORS = {
    "base": "#6B7280",
    "base_adaptive": "#B6BDC8",
    "network": "#1D4ED8",
    "network_adaptive": "#60A5FA",
}
MARKERS = {"base": "o", "base_adaptive": "s", "network": "D", "network_adaptive": "^"}
STYLES = {"base": "-", "base_adaptive": "--", "network": "-", "network_adaptive": "--"}
PARTS = [1, 3, 5, 7]
LAYOUTS = ["layout_18", "layout_22", "layout_32", "layout_37"]
LAYOUT_LABELS = {x: x.replace("layout_", "") for x in LAYOUTS}


def load_data():
    frames = [pd.read_csv(path) for path in SUMMARY_FILES]
    data = pd.concat(frames, ignore_index=True)
    data["bound_gap_pct"] = (
        (data["objective"] - data["best_bound"]) / data["objective"] * 100
    )
    return data


def plot_metric(data, value, ylabel, filename, y_min=0):
    fig, axes = plt.subplots(2, 2, figsize=(12.8, 7.2), sharex=True)
    axes = axes.ravel()
    for ax, part in zip(axes, PARTS):
        subset = data[data["part_count"] == part]
        for model in MODEL_ORDER:
            grouped = (
                subset[subset["model"] == model]
                .groupby("layout_name", as_index=False)[value]
                .mean()
                .set_index("layout_name")
                .reindex(LAYOUTS)
            )
            ax.plot(
                range(len(LAYOUTS)), grouped[value],
                color=COLORS[model], marker=MARKERS[model],
                linestyle=STYLES[model], linewidth=2.1, markersize=5,
                label=MODEL_LABELS[model],
            )
        ax.set_title(f"{part} Parts", loc="left", fontweight="bold", pad=8)
        ax.set_xticks(range(len(LAYOUTS)), [LAYOUT_LABELS[x] for x in LAYOUTS])
        ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylim(bottom=y_min)
        ax.set_xlabel("Layout cells")
    axes[0].set_ylabel(ylabel)
    axes[2].set_ylabel(ylabel)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.suptitle("", y=1)
    fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=2.2, w_pad=1.8)
    fig.savefig(OUT / filename, dpi=220, bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / filename.replace(".png", ".svg"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_slide(data):
    fig = plt.figure(figsize=(16, 9), facecolor="#F7F8FA")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1600)
    ax.set_ylim(0, 900)
    ax.axis("off")

    ax.add_patch(Rectangle((0, 0), 1600, 900, facecolor="#F7F8FA", edgecolor="none"))
    ax.add_patch(Rectangle((0, 0), 18, 900, facecolor="#4B5563", edgecolor="none"))
    ax.text(58, 832, "03", fontsize=30, fontweight="bold", color="white", va="center")
    ax.text(142, 832, "해결방법", fontsize=32, fontweight="bold", color="#4B5563", va="center")
    ax.text(1328, 836, "03. Experiment", fontsize=17, fontweight="bold", color="#6B7280")
    ax.plot([1328, 1532], [816, 816], color="#93C5FD", linewidth=4)

    ax.add_patch(FancyBboxPatch((70, 738), 410, 54, boxstyle="round,pad=0.02,rounding_size=8", facecolor="#64748B", edgecolor="none"))
    ax.text(92, 765, "실험 설계 및 모델별 품질 비교", fontsize=22, fontweight="bold", color="white", va="center")

    # Compact experiment setup block.
    ax.add_patch(FancyBboxPatch((70, 575), 1460, 132, boxstyle="round,pad=0.01,rounding_size=5", facecolor="white", edgecolor="#A5B4FC", linewidth=2))
    ax.text(94, 678, "실험 조건", fontsize=19, fontweight="bold", color="#374151")
    conditions = [
        "비교 모델  Base | Network | Base + Adaptive | Network + Adaptive",
        "부품 수  1 · 3 · 5 · 7        레이아웃  18 · 22 · 32 · 37칸",
        "생산규모  0.5x · 0.75x · 1.0x        랜덤 시드  1 · 2",
        "300초 제한 · MIP Gap 5% 기준  |  96개 인스턴스 × 4개 모델 = 384회 실행",
    ]
    for idx, line in enumerate(conditions):
        ax.text(94, 646 - idx * 25, line, fontsize=13.5, color="#4B5563")

    # Two chart placeholders with explanatory labels; actual charts are separate assets.
    for x, label, color in [(70, "Best Bound Gap", "#1D4ED8"), (815, "Final MIP Gap", "#2563EB")]:
        ax.add_patch(FancyBboxPatch((x, 120), 700, 420, boxstyle="round,pad=0.01,rounding_size=5", facecolor="white", edgecolor="#D1D5DB", linewidth=1.5))
        ax.add_patch(Rectangle((x, 500), 700, 40, facecolor="#EEF2FF", edgecolor="none"))
        ax.text(x + 20, 520, label, fontsize=18, fontweight="bold", color=color, va="center")
        ax.text(x + 350, 315, "그래프 삽입 영역", fontsize=20, color="#9CA3AF", ha="center", va="center")
        ax.text(x + 350, 270, "부품 수별 패널 · x축: 레이아웃 크기", fontsize=12, color="#9CA3AF", ha="center")

    ax.text(70, 78, "※ 현재 데이터에는 root LP relaxation bound가 없어, LP Bound가 아닌 normalized Best Bound Gap을 사용", fontsize=13, color="#6B7280")
    ax.text(1530, 45, "11", fontsize=18, fontweight="bold", color="#0EA5E9", ha="right")
    fig.savefig(OUT / "1차실험_실험설계_및_평가지표_슬라이드_시안.png", dpi=180, facecolor="#F7F8FA")
    plt.close(fig)


if __name__ == "__main__":
    frame = load_data()
    plot_metric(frame, "bound_gap_pct", "Best Bound Gap (%)", "1차실험_레이아웃별_Best_Bound_Gap.png")
    plot_metric(frame, "mip_gap", "Final MIP Gap (%)", "1차실험_레이아웃별_Final_MIP_Gap.png")
    make_slide(frame)
    print("Created charts and slide mockup in", OUT)
