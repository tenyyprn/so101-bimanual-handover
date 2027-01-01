"""lerobot-rollout with two fixes: ride through short motor-bus dropouts, and skip empty episodes.

Usage: same arguments as lerobot-rollout (film_policy_bi.sh calls this).
"""
import sys

import bus_retry  # noqa: F401  (patches MotorsBus.sync_read: ride through short bus dropouts)
from lerobot.scripts import lerobot_rollout

# Skip empty episodes instead of crashing. An episode ends with 0 frames when the right-arrow key is pressed
# in its first second (policy warm-up, no frame stored yet), e.g. a double press to skip the reset wait.
# Stock lerobot then raises "You must add one or several frames..." and the whole run stops.
from lerobot.datasets.lerobot_dataset import LeRobotDataset  # noqa: E402

_orig_save_episode = LeRobotDataset.save_episode


def save_episode(self, episode_data=None, *args, **kwargs):
    buf = getattr(getattr(self, "writer", None), "episode_buffer", None)
    if episode_data is None and buf is not None and buf.get("size", 0) == 0:
        print("[rollout_safe] episode has no frames (key pressed too early?) - skipped, run continues")
        return None
    return _orig_save_episode(self, episode_data, *args, **kwargs)


LeRobotDataset.save_episode = save_episode

if __name__ == "__main__":
    sys.exit(lerobot_rollout.main())
