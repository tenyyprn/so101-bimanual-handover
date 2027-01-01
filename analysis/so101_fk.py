"""Forward kinematics of one SO101 arm from the URDF (no extra libraries).

fk(deg5) takes the 5 body joints in degrees as LeRobot records them (shoulder_pan, shoulder_lift, elbow_flex,
wrist_flex, wrist_roll; calibration = so101_new_calib, zero at the middle of each joint's range) and returns the
gripper_frame_link position in metres, in the arm's base frame (x forward, z up; z = 0 at the bottom of the base).
"""
import xml.etree.ElementTree as ET
import os
from pathlib import Path

import numpy as np

# so101_new_calib.urdf from https://github.com/TheRobotStudio/SO-ARM100 (Simulation/SO101/). Set SO101_URDF to its path.
URDF = Path(os.environ.get("SO101_URDF", Path.home() / "SO-ARM100/Simulation/SO101/so101_new_calib.urdf"))
CHAIN = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper_frame_joint"]


def _rpy(r, p, y):
    cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


def _axis_angle(a, t):
    a = a / np.linalg.norm(a); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def _load():
    root = ET.parse(URDF).getroot(); joints = {}
    for j in root.findall("joint"):
        o = j.find("origin"); ax = j.find("axis")
        T = np.eye(4)
        T[:3, :3] = _rpy(*map(float, o.get("rpy").split())); T[:3, 3] = list(map(float, o.get("xyz").split()))
        joints[j.get("name")] = (T, np.array(list(map(float, ax.get("xyz").split()))) if ax is not None else None,
                                 j.get("type"))
    return [joints[n] for n in CHAIN]


_J = _load()


def fk(deg5):
    """deg5: (..., 5) joint angles in degrees -> (..., 3) gripper_frame position in metres."""
    q = np.deg2rad(np.asarray(deg5, float)); out = np.zeros(q.shape[:-1] + (3,))
    for idx in np.ndindex(q.shape[:-1]):
        T = np.eye(4)
        for k, (To, ax, typ) in enumerate(_J):
            T = T @ To
            if typ == "revolute":
                R = np.eye(4); R[:3, :3] = _axis_angle(ax, q[idx + (k,)]); T = T @ R
        out[idx] = T[:3, 3]
    return out


if __name__ == "__main__":
    for name, d in [("zero (middle of every range)", [0, 0, 0, 0, 0]),
                    ("rest pose of the recordings", [0, -104, 97, 70, 0])]:
        print(name, np.round(fk(d) * 100, 1), "cm")
