"""Ride through short motor-bus dropouts instead of crashing a recording.

2026-12-09: three recordings crashed with "There is no status packet!" on ALL six motors of one board, twice the
right follower, once the left leader (different USB roots, different power supplies), each time during the reset
period or right at an episode start. LeRobot retries only immediately (2 retries, a few ms), so a dropout of even
0.1 s kills the run and loses the current episode. Importing this module patches MotorsBus.sync_read: on a
ConnectionError it keeps retrying for up to RETRY_FOR_S, logging each event to logs/bus_glitches.log.
A follower whose motors restarted comes back with torque OFF and stays limp (Goal_Position writes do not turn
torque on), so continuing is safe; the log line says whether torque was off.
"""
import time
from datetime import datetime
from pathlib import Path

from lerobot.motors.motors_bus import MotorsBus

RETRY_FOR_S = 2.0
LOG = Path(__file__).resolve().parent / "logs" / "bus_glitches.log"
_orig = MotorsBus.sync_read


def _log(text):
    print(f"\n[bus_retry] {text}", flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {text}\n")


def sync_read(self, data_name, motors=None, *args, **kwargs):
    try:
        return _orig(self, data_name, motors, *args, **kwargs)
    except ConnectionError as err:
        t0 = time.time()
        _log(f"{self.port} {data_name}: {str(err)[:90]} -> retrying")
        while True:
            time.sleep(0.05)
            try:
                out = _orig(self, data_name, motors, *args, **kwargs)
            except ConnectionError:
                if time.time() - t0 > RETRY_FOR_S:
                    _log(f"{self.port}: no answer for {RETRY_FOR_S} s, giving up")
                    raise
                continue
            try:
                torque = _orig(self, "Torque_Enable", None, normalize=False)
                off = sorted(m for m, v in torque.items() if v == 0)
            except ConnectionError:
                off = "?"
            _log(f"{self.port}: back after {time.time() - t0:.2f} s; torque off on: {off or 'none'}")
            return out


MotorsBus.sync_read = sync_read
