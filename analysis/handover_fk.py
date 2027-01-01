"""Where and how high do the two grippers meet in the air handover? Forward kinematics on recorded joint angles.

Handover moment = the last frame before the left gripper starts to release (left gripper rises above RELEASE
after it has held the sponge), with the right gripper closed at that moment.
Heights need no calibration (both bases stand on the table; z = 0 at the base bottom).
The pose of the right base in the left base frame is MEASURED with a tape (photo, 2027-01-01): the two bases
stand parallel, 21.5 cm apart, the right arm on the -y side. As a check, the same pose is also fitted on the 46
demonstrations (2D Kabsch, the two gripper points made to coincide at the handover).

Usage: python3 analysis/handover_fk.py
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from so101_fk import fk  # noqa: E402

H = Path.home() / ".cache/huggingface/lerobot/tenyyprn"
DEMO, ROLL = "bi_air_48_trim", "rollout_air_ft_20261231_164132"
BASE_MEASURED = np.array([0.0, 0.0, -0.215])   # yaw (rad), x, y (m) of the right base in the left base frame
OPEN, HOLD_MAX, RELEASE = 15.0, 5.0, 5.0   # gripper values (0 = closed, ~30 = open in these recordings)


def load(name):
    df = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(str(H / name / "data/*/*.parquet")))])
    return np.stack(df["observation.state"].values), df.episode_index.values, df.timestamp.values


def events(s, t):
    """Return dict of frame indices: left grasp on the table, handover, right release over the box."""
    lg, rg = s[:, 5], s[:, 11]
    i_open = np.argmax(lg > OPEN)                                    # left opens to grasp
    i_grasp = i_open + np.argmax(lg[i_open:] < HOLD_MAX)            # left closed on the sponge
    rel = np.where((lg[i_grasp:] > RELEASE))[0]
    if len(rel) == 0:
        return None
    i_rel = i_grasp + rel[0]                                        # left starts releasing
    i_h = i_rel - 1                                                 # handover moment
    if rg[i_h] > HOLD_MAX or not (rg[:i_h] > OPEN).any():          # right must have opened, then closed
        return None
    after = np.where(rg[i_rel:] > OPEN)[0]
    i_drop = i_rel + after[0] if len(after) else None              # right opens over the box
    return dict(grasp=i_grasp, handover=i_h, drop=i_drop, t_h=t[i_h] - t[0])


def per_episode(name):
    s, e, t = load(name); rows = []
    for ep in np.unique(e):
        m = e == ep; ev = events(s[m], t[m])
        if ev is None:
            print(f"{name} ep{ep}: handover not found"); continue
        L = fk(s[m][:, :5]); R = fk(s[m][:, 6:11])
        rows.append(dict(ep=int(ep), L=L[ev["handover"]], R=R[ev["handover"]], Lgrasp=L[ev["grasp"]],
                         Rdrop=R[ev["drop"]] if ev["drop"] is not None else None, t_h=ev["t_h"],
                         Lz_max=L[ev["grasp"]:ev["handover"] + 1, 2].max()))
    return rows


def transform(p, R):
    c, s_ = np.cos(p[0]), np.sin(p[0])
    return np.c_[c * R[:, 0] - s_ * R[:, 1] + p[1], s_ * R[:, 0] + c * R[:, 1] + p[2], R[:, 2]]


def main():
    demo, roll = per_episode(DEMO), per_episode(ROLL)
    Ld = np.array([r["L"] for r in demo]); Rd = np.array([r["R"] for r in demo])
    # right base pose in the left base frame (rotation about z + x, y): 2D least squares (Kabsch), closed form
    a, b = Rd[:, :2], Ld[:, :2]; ca, cb = a.mean(0), b.mean(0)
    U, _, Vt = np.linalg.svd((a - ca).T @ (b - cb)); Rm = (U @ Vt).T
    if np.linalg.det(Rm) < 0:
        Vt[-1] *= -1; Rm = (U @ Vt).T
    tr = cb - Rm @ ca
    p = np.array([np.arctan2(Rm[1, 0], Rm[0, 0]), tr[0], tr[1]])
    out = {"base_measured": {"yaw_deg": 0.0, "x_cm": 0.0, "y_cm": -21.5},
           "base_fitted_check": {"yaw_deg": float(np.rad2deg(p[0]) % 360), "x_cm": p[1] * 100, "y_cm": p[2] * 100,
                                  "distance_cm": float(np.hypot(p[1], p[2]) * 100)}}
    for label, rows in [("demo", demo), ("rollout", roll)]:
        L = np.array([r["L"] for r in rows]); R = transform(BASE_MEASURED, np.array([r["R"] for r in rows]))
        d_xy = np.linalg.norm((L - R)[:, :2], axis=1) * 100
        out[label] = {
            "n": len(rows),
            "handover_height_left_cm": [float(L[:, 2].mean() * 100), float(L[:, 2].std() * 100), float(L[:, 2].min() * 100), float(L[:, 2].max() * 100)],
            "handover_height_right_cm": [float(R[:, 2].mean() * 100), float(R[:, 2].std() * 100), float(R[:, 2].min() * 100), float(R[:, 2].max() * 100)],
            "grasp_height_left_cm": float(np.mean([r["Lgrasp"][2] for r in rows]) * 100),
            "gap_xy_cm": [float(d_xy.mean()), float(d_xy.max())],
            "gap_3d_cm": [float(np.linalg.norm(L - R, axis=1).mean() * 100), float(np.linalg.norm(L - R, axis=1).max() * 100)],
            "gap_xy_cm_with_fitted_base": [float(np.linalg.norm((L - transform(p, np.array([r["R"] for r in rows])))[:, :2], axis=1).mean() * 100)],
            "dist_from_bases_cm": [float(np.linalg.norm(L[:, :2], axis=1).mean() * 100), float(np.linalg.norm(L[:, :2] - BASE_MEASURED[1:], axis=1).mean() * 100)],
            "gap_z_cm": [float(((L - R)[:, 2] * 100).mean()), float(((L - R)[:, 2] * 100).std())],
            "handover_point_spread_cm": [float(x) for x in L[:, :2].std(0) * 100],
            "t_handover_s": [float(np.mean([r["t_h"] for r in rows])), float(np.min([r["t_h"] for r in rows])), float(np.max([r["t_h"] for r in rows]))],
        }
    json.dump(out, open(Path(__file__).parent / "handover_fk.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    B = BASE_MEASURED
    np.savez(Path(__file__).parent / "handover_fk.npz", p=B, p_fit=p,
             Ld=Ld, Rd=transform(B, Rd),
             Lr=np.array([r["L"] for r in roll]), Rr=transform(B, np.array([r["R"] for r in roll])),
             Lgr=np.array([r["Lgrasp"] for r in roll]), Lgd=np.array([r["Lgrasp"] for r in demo]),
             Rdr=transform(B, np.array([r["Rdrop"] for r in roll if r["Rdrop"] is not None])))


if __name__ == "__main__":
    main()
