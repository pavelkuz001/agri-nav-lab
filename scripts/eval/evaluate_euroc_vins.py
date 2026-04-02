#!/usr/bin/env python3
from pathlib import Path
import argparse
import json
import numpy as np


def load_csv(path: Path) -> np.ndarray:
    return np.genfromtxt(path, delimiter=",", comments="#")


def load_vio(path: Path):
    data = load_csv(path)
    if data.ndim == 1:
        data = data.reshape(1, -1)
    ts = data[:, 0].astype(np.int64)
    pos = data[:, 1:4].astype(np.float64)
    return ts, pos


def load_gt(path: Path):
    data = load_csv(path)
    if data.ndim == 1:
        data = data.reshape(1, -1)
    ts = data[:, 0].astype(np.int64)
    pos = data[:, 1:4].astype(np.float64)
    return ts, pos


def interpolate_gt(vio_ts: np.ndarray, gt_ts: np.ndarray, gt_pos: np.ndarray):
    mask = (vio_ts >= gt_ts[0]) & (vio_ts <= gt_ts[-1])
    ts = vio_ts[mask].astype(np.float64)
    x = np.interp(ts, gt_ts, gt_pos[:, 0])
    y = np.interp(ts, gt_ts, gt_pos[:, 1])
    z = np.interp(ts, gt_ts, gt_pos[:, 2])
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
        "# EuRoC VINS-Fusion metrics",
        "",
        f"- pose_count: {metrics['pose_count']}",
        f"- matched_pose_count: {metrics['matched_pose_count']}",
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
    path.write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vio", required=True)
    parser.add_argument("--gt", required=True)
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    args = parser.parse_args()

    vio_path = Path(args.vio)
    gt_path = Path(args.gt)
    runtime_path = Path(args.runtime)
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)

    vio_ts, vio_pos = load_vio(vio_path)
    gt_ts, gt_pos = load_gt(gt_path)

    mask, gt_interp = interpolate_gt(vio_ts, gt_ts, gt_pos)
    vio_ts_matched = vio_ts[mask]
    vio_pos_matched = vio_pos[mask]

    aligned_vio_pos, r, t = rigid_align(vio_pos_matched, gt_interp)
    errors = np.linalg.norm(aligned_vio_pos - gt_interp, axis=1)

    runtime_seconds = float(runtime_path.read_text().strip())
    duration_seconds = float((vio_ts_matched[-1] - vio_ts_matched[0]) / 1e9) if len(vio_ts_matched) > 1 else 0.0
    pose_rate = float(len(vio_ts_matched) / duration_seconds) if duration_seconds > 0 else 0.0
    real_time_factor = float(duration_seconds / runtime_seconds) if runtime_seconds > 0 else 0.0

    metrics = {
        "pose_count": int(len(vio_ts)),
        "matched_pose_count": int(len(vio_ts_matched)),
        "trajectory_duration_s": duration_seconds,
        "runtime_seconds": runtime_seconds,
        "real_time_factor": real_time_factor,
        "estimated_pose_rate_hz": pose_rate,
        "estimated_trajectory_length_m": trajectory_length(aligned_vio_pos),
        "gt_trajectory_length_m": trajectory_length(gt_interp),
        "ate_rmse_m": float(np.sqrt(np.mean(errors ** 2))),
        "ate_mean_m": float(np.mean(errors)),
        "ate_median_m": float(np.median(errors)),
        "ate_max_m": float(np.max(errors)),
        "final_position_error_m": float(errors[-1]),
        "alignment_rotation": r.tolist(),
        "alignment_translation": t.tolist()
    }

    out_json.write_text(json.dumps(metrics, indent=2))
    save_markdown(out_md, metrics)

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
