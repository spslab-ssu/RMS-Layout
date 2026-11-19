"""Generate presentation graphs from the LP-only experiment summary."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


HERE = Path(__file__).resolve().parent
DATA = HERE / "lp_summary.csv"
PARTS = [1, 3, 5, 7]
LAYOUTS = ["layout_18", "layout_22", "layout_32", "layout_37"]
MODELS = ["base", "base_adaptive", "network", "network_adaptive"]
LABELS = {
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


def make_graph(data, column, ylabel, filename):
    fig, axes = plt.subplots(2, 2, figsize=(12.8, 7.2), sharex=True)
    axes = axes.ravel()
    for ax, part in zip(axes, PARTS):
        part_data = data[data["part_count"] == part]
        for model in MODELS:
            values = (
                part_data[part_data["model"] == model]
                .groupby("layout_name")[column]
                .mean()
                .reindex(LAYOUTS)
            )
            ax.plot(
                range(len(LAYOUTS)), values,
                label=LABELS[model], color=COLORS[model],
                marker=MARKERS[model], linestyle=STYLES[model],
                linewidth=2.2, markersize=5,
            )
        ax.set_title(f"{part} Parts", loc="left", fontweight="bold")
        ax.set_xticks(range(len(LAYOUTS)), [x.replace("layout_", "") for x in LAYOUTS])
        ax.set_xlabel("Layout cells")
        ax.grid(axis="y", alpha=0.25)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_axisbelow(True)
    axes[0].set_ylabel(ylabel)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=2.2, w_pad=1.8)
    fig.savefig(HERE / filename, dpi=220, bbox_inches="tight", facecolor="white")
    fig.savefig(HERE / filename.replace(".png", ".svg"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    data = pd.read_csv(DATA)
    if data["lp_relaxation_bound"].isna().any():
        raise ValueError("lp_relaxation_bound에 null 값이 있습니다.")
    make_graph(
        data,
        "lp_relaxation_bound",
        "Initial LP relaxation bound",
        "1차실험_레이아웃별_초기_LP_relaxation_bound.png",
    )
    make_graph(
        data,
        "lp_relaxation_seconds",
        "LP relaxation time (s)",
        "1차실험_레이아웃별_LP_relaxation_시간.png",
    )
    # The MIP summaries provide an incumbent objective for 380/384 rows.
    # This is an incumbent-relative gap, not a gap to the unknown true optimum.
    source = HERE.parent / "1차 실험"
    mip = pd.concat([pd.read_csv(source / f"{part}_summary.csv") for part in [1, 3, 5, 7]], ignore_index=True)
    keys = ["experiment_id", "layout_name", "model"]
    data = data.merge(mip[keys + ["objective"]], on=keys, how="left", suffixes=("", "_mip"))
    data["lp_bound_gap_to_incumbent_pct"] = (
        (data["objective_mip"] - data["lp_relaxation_bound"])
        / data["objective_mip"]
        * 100
    )
    make_graph(
        data.dropna(subset=["lp_bound_gap_to_incumbent_pct"]),
        "lp_bound_gap_to_incumbent_pct",
        "LP bound gap to incumbent (%)",
        "1차실험_레이아웃별_LP_bound_gap_to_incumbent.png",
    )
    print(f"Created LP graphs in {HERE}")


if __name__ == "__main__":
    main()
