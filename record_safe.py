"""lerobot-record with two fixes: ignore a stale right-arrow press, and ride through short motor-bus dropouts (bus_retry.py).

Saving an episode (video encoding) blocks for ~20 s after the reset period. A right-arrow press during that
save sets events["exit_early"], so the NEXT episode's record_loop stops on its very first frame; the empty
episode then crashes save_episode ("You must add one or several frames..."). Clearing the flag when each
loop starts drops such stale presses; presses during an episode or reset still work as usual.
Usage: same arguments as lerobot-record (record_bi.sh calls this).
"""
import sys

import bus_retry  # noqa: F401  (patches MotorsBus.sync_read: ride through short bus dropouts)
from lerobot.scripts import lerobot_record

_orig_record_loop = lerobot_record.record_loop


def record_loop(*args, **kwargs):
    events = kwargs.get("events", args[1] if len(args) > 1 else None)
    if events is not None and events.get("exit_early"):
        print("(ignored a right-arrow press made while the previous episode was saving)")
        events["exit_early"] = False
    return _orig_record_loop(*args, **kwargs)


lerobot_record.record_loop = record_loop

if __name__ == "__main__":
    sys.exit(lerobot_record.main())
