#!/usr/bin/env bash
# Bimanual teleoperation only (no recording) for practice. Ctrl+C to stop — support both followers, torque turns off.
# Left = first pair (my_follower / my_leader hardware), right = second pair; calibrations bimanual_{left,right}.json.
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
source ./bimanual.sh
source ./cameras.sh   # run_with_connect_retry: retry a follower "Incorrect status packet" glitch at connect (up to 3 times)

run_with_connect_retry lerobot-teleoperate \
  --robot.type=bi_so_follower --robot.id=bimanual \
  --robot.left_arm_config.port="$LEFT_FOLLOWER" --robot.right_arm_config.port="$RIGHT_FOLLOWER" \
  --teleop.type=bi_so_leader --teleop.id=bimanual \
  --teleop.left_arm_config.port="$LEFT_LEADER" --teleop.right_arm_config.port="$RIGHT_LEADER"
