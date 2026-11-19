"""Create compact first-experiment charts and a presentation slide mockup.

The source summaries do not contain a root LP relaxation bound.  Therefore
the bound chart intentionally uses the normalized final Best Bound Gap.
"""

from pathlib import Path
import glob

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
SUMMARY_FILES = sorted(SOURCE.glob("*_summary.csv"))
OUT = HERE

plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10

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
    data["mip_gap_pct"] = data["mip_gap"] * 100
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
    image = Image.new("RGB", (1600, 900), "#F7F8FA")
    draw = ImageDraw.Draw(image)
    font_path = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
    def font(size, bold=False):
        try:
            return ImageFont.truetype(font_path, size, index=1 if bold else 0)
        except OSError:
            return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", size)
    small, section, title = font(18), font(23, True), font(34, True)
    draw.rectangle((0, 0, 18, 900), fill="#4B5563")
    draw.text((58, 28), "04", font=title, fill="#4B5563")
    draw.text((142, 28), "실험", font=title, fill="#4B5563")
    draw.text((1328, 42), "04. Experiment", font=small, fill="#6B7280")
    draw.line((1328, 72, 1532, 72), fill="#93C5FD", width=4)
    draw.rounded_rectangle((70, 105, 480, 160), radius=8, fill="#64748B")
    draw.text((92, 118), "실험 설계 및 모델별 품질 비교", font=section, fill="white")
    draw.rounded_rectangle((70, 195, 1530, 325), radius=6, fill="white", outline="#A5B4FC", width=3)
    draw.text((94, 215), "실험 조건", font=section, fill="#374151")
    lines = [
        "비교 모델  Base | Network | Base + Adaptive | Network + Adaptive",
        "부품 수  1 · 3 · 5 · 7        레이아웃  18 · 22 · 32 · 37칸",
        "생산규모  0.5x · 0.75x · 1.0x        랜덤 시드  1 · 2",
        "300초 제한 · MIP Gap 5% 기준  |  96개 인스턴스 × 4개 모델 = 384회 실행",
    ]
    for idx, line in enumerate(lines):
        draw.text((94, 252 + idx * 22), line, font=small, fill="#4B5563")
    chart_files = [
        (70, "Runtime (elapsed wall seconds)", "#1D4ED8", "1차실험_레이아웃별_실행시간.png"),
        (815, "Final MIP Gap", "#2563EB", "1차실험_레이아웃별_Final_MIP_Gap.png"),
    ]
    for x, label, color, chart_file in chart_files:
        draw.rounded_rectangle((x, 360, x + 700, 770), radius=6, fill="white", outline="#D1D5DB", width=2)
        draw.rectangle((x, 360, x + 700, 405), fill="#EEF2FF")
        draw.text((x + 20, 370), label, font=section, fill=color)
        chart = Image.open(OUT / chart_file).convert("RGB")
        chart.thumbnail((680, 350), Image.Resampling.LANCZOS)
        image.paste(chart, (x + 10, 415))
    draw.text((70, 815), "※ 실행시간은 elapsed wall seconds, MIP Gap은 제한시간 종료 시 최종값 기준", font=small, fill="#6B7280")
    draw.text((1510, 835), "11", font=small, fill="#0EA5E9")
    image.save(OUT / "1차실험_실험설계_및_평가지표_슬라이드_시안.png")


if __name__ == "__main__":
    frame = load_data()
    plot_metric(frame, "elapsed_wall_seconds", "Elapsed wall time (s)", "1차실험_레이아웃별_실행시간.png")
    plot_metric(frame, "mip_gap_pct", "Final MIP Gap (%)", "1차실험_레이아웃별_Final_MIP_Gap.png")
    make_slide(frame)
    print("Created charts and slide mockup in", OUT)
