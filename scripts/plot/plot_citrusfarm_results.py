#!/usr/bin/env python3
from pathlib import Path
import csv
import numpy as np
import matplotlib.pyplot as plt


def load_lio_csv(path: Path):
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    ts = []
    pos = []

    for row in rows:
        ts.append(float(row["%time"]) / 1e9)

        if "field.pose.pose.position.x" in row:
            x = float(row["field.pose.pose.position.x"])
            y = float(row["field.pose.pose.position.y"])
            z = float(row["field.pose.pose.position.z"])
        else:
            x = float(row["field_pose_pose_position_x"])
            y = float(row["field_pose_pose_position_y"])
            z = float(row["field_pose_pose_position_z"])

        pos.append([x, y, z])

    return np.array(ts, dtype=np.float64), np.array(pos, dtype=np.float64)


def load_gt_csv(path: Path):
    ts = []
    pos = []

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            ts.append(float(parts[0]))
            pos.append([float(parts[1]), float(parts[2]), float(parts[3])])

    return np.array(ts, dtype=np.float64), np.array(pos, dtype=np.float64)


def interpolate_reference(query_ts, ref_ts, ref_pos):
    mask = (query_ts >= ref_ts[0]) & (query_ts <= ref_ts[-1])
    ts = query_ts[mask]
    x = np.interp(ts, ref_ts, ref_pos[:, 0])
    y = np.interp(ts, ref_ts, ref_pos[:, 1])
    z = np.interp(ts, ref_ts, ref_pos[:, 2])
    return mask, np.column_stack([x, y, z])


def rigid_align(source, target):
    src_mean = source.mean(axis=0)
    tgt_mean = target.mean(axis=0)

    src_centered = source - src_mean
    tgt_centered = target - tgt_mean

    h = src_centered.T @ tgt_centered
    u, _, vt = np.linalg.svd(h)
    r = vt.T @ u.T

    if np.linalg.det(r) < 0:
        vt[-1, :] *= -1
        r = vt.T @ u.T

    t = tgt_mean - r @ src_mean
    aligned = (r @ source.T).T + t
    return aligned


def trajectory_length_over_time(pos):
    if len(pos) == 0:
        return np.array([])
    d = np.linalg.norm(np.diff(pos, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(d)])


def main():
    odom_path = Path("results/citrus_farm/01_13B_Jackal/odometry.csv")
    gt_path = Path("data/raw/citrus_farm/01_13B_Jackal/ground_truth/gt.csv")
    out_dir = Path("results/citrus_farm/01_13B_Jackal/plots")
    out_dir.mkdir(parents=True, exist_ok=True)

    odom_ts, odom_pos = load_lio_csv(odom_path)
    gt_ts, gt_pos = load_gt_csv(gt_path)

    mask, gt_interp = interpolate_reference(odom_ts, gt_ts, gt_pos)
    odom_ts = odom_ts[mask]
    odom_pos = odom_pos[mask]

    aligned_odom = rigid_align(odom_pos, gt_interp)
    errors = np.linalg.norm(aligned_odom - gt_interp, axis=1)

    t_rel = odom_ts - odom_ts[0]
    odom_len = trajectory_length_over_time(aligned_odom)
    gt_len = trajectory_length_over_time(gt_interp)

    # 1. XY trajectory
    plt.figure(figsize=(8, 6))
    plt.plot(gt_interp[:, 0], gt_interp[:, 1], label="Ground truth")
    plt.plot(aligned_odom[:, 0], aligned_odom[:, 1], label="LIO-SAM aligned")
    plt.xlabel("X [m]")
    plt.ylabel("Y [m]")
    plt.title("CitrusFarm trajectory: GT vs LIO-SAM")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out_dir / "trajectory_xy.png", dpi=200)
    plt.close()

    # 2. Error vs time
    plt.figure(figsize=(8, 4.5))
    plt.plot(t_rel, errors)
    plt.xlabel("Time [s]")
    plt.ylabel("Position error [m]")
    plt.title("ATE over time")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out_dir / "error_vs_time.png", dpi=200)
    plt.close()

    # 3. Histogram
    plt.figure(figsize=(7, 4.5))
    plt.hist(errors, bins=30)
    plt.xlabel("Position error [m]")
    plt.ylabel("Count")
    plt.title("ATE histogram")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out_dir / "error_histogram.png", dpi=200)
    plt.close()

    # 4. CDF
    plt.figure(figsize=(7, 4.5))
    xs = np.sort(errors)
    ys = np.arange(1, len(xs) + 1) / len(xs)
    plt.plot(xs, ys)
    plt.xlabel("Position error [m]")
    plt.ylabel("CDF")
    plt.title("ATE CDF")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out_dir / "error_cdf.png", dpi=200)
    plt.close()

    # 5. Cumulative trajectory length
    plt.figure(figsize=(8, 4.5))
    plt.plot(t_rel, gt_len, label="Ground truth")
    plt.plot(t_rel, odom_len, label="LIO-SAM aligned")
    plt.xlabel("Time [s]")
    plt.ylabel("Cumulative path length [m]")
    plt.title("Cumulative trajectory length")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out_dir / "cumulative_length.png", dpi=200)
    plt.close()

    # 6. Summary text
    summary = [
        "CitrusFarm LIO-SAM visualization summary",
        "",
        f"pose_count: {len(odom_ts)}",
        f"trajectory_duration_s: {t_rel[-1]:.3f}",
        f"ate_rmse_m: {np.sqrt(np.mean(errors ** 2)):.6f}",
        f"ate_mean_m: {np.mean(errors):.6f}",
        f"ate_median_m: {np.median(errors):.6f}",
        f"ate_max_m: {np.max(errors):.6f}",
        f"final_position_error_m: {errors[-1]:.6f}",
        f"estimated_trajectory_length_m: {odom_len[-1]:.3f}",
        f"gt_trajectory_length_m: {gt_len[-1]:.3f}",
    ]
    (out_dir / "summary.txt").write_text("\n".join(summary), encoding="utf-8")

    print(f"Saved plots to: {out_dir}")


if __name__ == "__main__":
    main()