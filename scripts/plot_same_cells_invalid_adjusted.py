#!/usr/bin/env python3
"""Plot the same-cell uniform-ray model with near-field invalid returns.

Input summary.csv is produced by compare_mid360_bag_same_cells.py.  The
near-field invalid-return curve is an approximate piecewise-linear reading of
Liu et al., Nature Communications 16, 7411 (2025), Fig. 7(b).
"""

from pathlib import Path
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def invalid_rate(distance_m):
    """Approximate Fig. 7(b), with a short transition to zero beyond 1 m."""
    d = np.asarray(distance_m, dtype=float)
    xp = np.array([0.10, 0.15, 0.50, 1.00, 1.20, 2.20])
    fp = np.array([0.80, 0.80, 0.34, 0.10, 0.00, 0.00])
    out = np.interp(d, xp, fp, left=fp[0], right=fp[-1])
    return float(out) if out.ndim == 0 else out


def rmse(a, b):
    return float(np.sqrt(np.mean((np.asarray(a) - np.asarray(b)) ** 2)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    data = pd.read_csv(args.summary).sort_values("target_distance_m")
    data["invalid_rate_reference"] = invalid_rate(data["target_distance_m"])
    data["valid_rate_reference"] = 1.0 - data["invalid_rate_reference"]
    data["model_expected_invalid_adjusted"] = (
        data["model_expected_mean"] * data["valid_rate_reference"]
    )
    data["original_model_error"] = data["model_expected_mean"] - data["observed_mean"]
    data["adjusted_model_error"] = (
        data["model_expected_invalid_adjusted"] - data["observed_mean"]
    )
    data.to_csv(args.output_dir / "same_cells_invalid_adjusted_summary.csv", index=False)

    total_original_rmse = rmse(data["observed_mean"], data["model_expected_mean"])
    total_adjusted_rmse = rmse(
        data["observed_mean"], data["model_expected_invalid_adjusted"]
    )
    near = data["target_distance_m"] <= 1.0 + 1e-9
    near_original_rmse = rmse(
        data.loc[near, "observed_mean"], data.loc[near, "model_expected_mean"]
    )
    near_adjusted_rmse = rmse(
        data.loc[near, "observed_mean"],
        data.loc[near, "model_expected_invalid_adjusted"],
    )

    plt.rcParams.update({
        "font.family": "Noto Sans CJK JP",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.labelsize": 12,
        "legend.fontsize": 9.5,
    })
    fig, ax = plt.subplots(figsize=(12, 7.2))
    x = data["target_distance_m"]

    ax.scatter(x, data["observed_mean"], s=58, marker="o", alpha=.88,
               label="Rosbag平均（0点を含む）", color="#087e8b", zorder=5)
    ax.plot(x, data["model_expected_mean"], linewidth=2.2, linestyle="--",
            label="補正前：TF姿勢反映・一様レイモデル", color="#a86a52",
            alpha=.72, zorder=2)
    ax.plot(x, data["model_expected_invalid_adjusted"], linewidth=2.8,
            label="補正後：一様レイモデル × 近距離有効点率", color="#d9485f",
            zorder=4)
    ax.scatter(x, data["observed_median"], s=42, marker="D", alpha=.52,
               label="Rosbag中央値", color="#4ea6ab", zorder=3)
    ax.scatter(x, data["observed_p95"], s=46, marker="s", alpha=.50,
               label="Rosbag 95パーセンタイル", color="#76609f", zorder=3)
    ax.axvspan(.3, 1.0, color="#d9485f", alpha=.055,
               label="論文で近距離欠測が確認された範囲")

    ax.annotate(
        "0.3 m：137.8 → 54.7点\nRosbag平均：59.1点",
        xy=(.3, data.iloc[0]["model_expected_invalid_adjusted"]),
        xytext=(.55, 85), fontsize=9.5, color="#8f1537",
        arrowprops=dict(arrowstyle="->", color="#8f1537"),
    )
    ax.text(
        .98, .58,
        f"RMSE（全距離）  {total_original_rmse:.2f} → {total_adjusted_rmse:.2f} 点\n"
        f"RMSE（0.3–1.0 m）  {near_original_rmse:.2f} → {near_adjusted_rmse:.2f} 点",
        transform=ax.transAxes, ha="right", va="top", fontsize=10,
        bbox=dict(boxstyle="round,pad=.45", facecolor="white", edgecolor="#d9485f", alpha=.9),
    )

    ax.set_xlabel("LiDARから前方対象格子までの距離 [m]")
    ax.set_ylabel("10 cm格子・1クラウド当たり点数")
    ax.set_title(
        "同一odom格子：rosbagと近距離無効点率を反映した一様レイモデル\n"
        r"$N_{adjusted}(d)=N_{uniform}(d)\,[1-p_{invalid}(d)]$"
    )
    ax.set_xlim(.25, 2.25)
    ax.set_ylim(-5, 145)
    ax.grid(alpha=.25)
    ax.legend(loc="upper right")
    fig.text(
        .5, .012,
        "無効点率：Liu et al., Nature Communications 16, 7411 (2025), Fig. 7(b)の概略値。黒い布・固定FOVの参考モデル。",
        ha="center", fontsize=8.5, color="#555555",
    )
    fig.tight_layout(rect=(0, .035, 1, 1))
    fig.savefig(args.output_dir / "normal_rosbag_points_model_invalid_adjusted.png",
                dpi=220, bbox_inches="tight")
    plt.close(fig)

    print(f"RMSE all: {total_original_rmse:.6f} -> {total_adjusted_rmse:.6f}")
    print(f"RMSE 0.3-1.0 m: {near_original_rmse:.6f} -> {near_adjusted_rmse:.6f}")


if __name__ == "__main__":
    main()
