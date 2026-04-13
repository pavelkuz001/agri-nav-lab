#!/usr/bin/env python3
from pathlib import Path
import argparse
import csv
import json
import numpy as np


def load_lio_csv(path: Path):
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        raise ValueError(f"No rows found in {path}")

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
            if len(parts) < 4:
                continue
            ts.append(float(parts[0]))
            pos.append([float(parts[1]), float(parts[2]), float(parts[3])])

    if not ts:
        raise ValueError(f"No GT rows found in {path}")

    return np.array(ts, dtype=np.float64), np.array(pos, dtype=np.float64)


def interpolate_reference(query_ts: np.ndarray, ref_ts: np.ndarray, ref_pos: np.ndarray):
    mask = (query_ts >= ref_ts[0]) & (query_ts <= ref_ts[-1])
    ts = query_ts[mask]
    x = np.interp(ts, ref_ts, ref_pos[:, 0])
    y = np.interp(ts, ref_ts, ref_pos[:, 1])
    z = np.interp(ts, ref_ts, ref_pos[:, 2])
    interp = np.column_stack([x, y, z])
    return mask, interp


def rigid_align(source: np.ndarray, target: np.ndarray):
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
    return aligned, r, t


def trajectory_length(pos: np.ndarray) -> float:
    if len(pos) < 2:
        return 0.0
    return float(np.linalg.norm(np.diff(pos, axis=0), axis=1).sum())


def save_markdown(path: Path, metrics: dict):
    lines = [
        "# CitrusFarm LIO-SAM evaluation",
        "",
        "> Reference source: gt.csv from CitrusFarm ground truth.",
        "> Evaluated on the IMU-retimed bag and with deskew disabled.",
        "",
        f"- pose_count: {metrics['pose_count']}",
        f"- matched_pose_count: {metrics['matched_pose_count']}",
        f"- overlap_start_s: {metrics['overlap_start_s']:.6f}",
        f"- overlap_end_s: {metrics['overlap_end_s']:.6f}",
        f"- trajectory_duration_s: {metrics['trajectory_duration_s']:.3f}",
        f"- runtime_seconds: {metrics['runtime_seconds']:.3f}",
        f"- real_time_factor: {metrics['real_time_factor']:.3f}",
        f"- estimated_pose_rate_hz: {metrics['estimated_pose_rate_hz']:.3f}",
        f"- estimated_trajectory_length_m: {metrics['estimated_trajectory_length_m']:.3f}",
        f"- gt_trajectory_length_m: {metrics['gt_trajectory_length_m']:.3f}",
        f"- ate_rmse_m: {metrics['ate_rmse_m']:.6f}",
        f"- ate_mean_m: {metrics['ate_mean_m']:.6f}",
        f"- ate_median_m: {metrics['ate_median_m']:.6f}",
        f"- ate_max_m: {metrics['ate_max_m']:.6f}",
        f"- final_position_error_m: {metrics['final_position_error_m']:.6f}",
        ""
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--odom", required=True)
    parser.add_argument("--gt", required=True)
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    args = parser.parse_args()

    odom_path = Path(args.odom)
    gt_path = Path(args.gt)
    runtime_path = Path(args.runtime)
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)

    odom_ts, odom_pos = load_lio_csv(odom_path)
    gt_ts, gt_pos = load_gt_csv(gt_path)

    mask, gt_interp = interpolate_reference(odom_ts, gt_ts, gt_pos)
    odom_ts_matched = odom_ts[mask]
    odom_pos_matched = odom_pos[mask]

    if len(odom_ts_matched) < 2:
        raise ValueError("Not enough overlapping poses between odometry and GT")

    aligned_odom, r, t = rigid_align(odom_pos_matched, gt_interp)
    errors = np.linalg.norm(aligned_odom - gt_interp, axis=1)

    runtime_seconds = float(runtime_path.read_text().strip())
    duration_seconds = float(odom_ts_matched[-1] - odom_ts_matched[0])
    pose_rate = float(len(odom_ts_matched) / duration_seconds) if duration_seconds > 0 else 0.0
    real_time_factor = float(duration_seconds / runtime_seconds) if runtime_seconds > 0 else 0.0

    metrics = {
        "pose_count": int(len(odom_ts)),
        "matched_pose_count": int(len(odom_ts_matched)),
        "overlap_start_s": float(odom_ts_matched[0]),
        "overlap_end_s": float(odom_ts_matched[-1]),
        "trajectory_duration_s": duration_seconds,
        "runtime_seconds": runtime_seconds,
        "real_time_factor": real_time_factor,
        "estimated_pose_rate_hz": pose_rate,
        "estimated_trajectory_length_m": trajectory_length(aligned_odom),
        "gt_trajectory_length_m": trajectory_length(gt_interp),
        "ate_rmse_m": float(np.sqrt(np.mean(errors ** 2))),
        "ate_mean_m": float(np.mean(errors)),
        "ate_median_m": float(np.median(errors)),
        "ate_max_m": float(np.max(errors)),
        "final_position_error_m": float(errors[-1]),
        "alignment_rotation": r.tolist(),
        "alignment_translation": t.tolist()
    }

    out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    save_markdown(out_md, metrics)

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()