#!/usr/bin/env bash
# Bimanual SO101 data recording (left arm picks -> places on the shared spot on the line -> right arm puts it in the box).
# Usage: ./record_bi.sh <dataset_name> <num_episodes> "<task description>" [reset_seconds] [episode_seconds]
#   defaults: reset 30, episode 45
#   e.g. ./record_bi.sh bi_relay_pilot 10 "Left arm places the sponge on the handover spot, right arm puts it in the box"
# Saved to ~/.cache/huggingface/lerobot/tenyyprn/<dataset_name>_<timestamp>/
# Stop ./preview_live.sh first: a camera can be opened by only one program at a time.
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
source ./cameras.sh   # check_cameras, run_with_connect_retry
source ./bimanual.sh  # ports, BI_CAMERAS, setup_*_camera

NAME="${1:-bi_test}"
EPISODES="${2:-2}"
TASK="${3:-Left arm places the sponge on the handover spot, right arm puts it in the box}"
RESET="${4:-30}"
EPISODE_TIME="${5:-45}"
ROBOT_TYPE=bi_so_follower

# guard against typos like: ./record_bi.sh bi_test2"Left arm ..."
if [[ ! "$NAME" =~ ^[A-Za-z0-9_-]+$ ]] || [[ ! "$EPISODES" =~ ^[0-9]+$ ]] || [[ ! "$RESET" =~ ^[0-9]+$ ]] || [[ ! "$EPISODE_TIME" =~ ^[0-9]+$ ]]; then
  echo "Error: check spaces between arguments."
  echo "  Usage: ./record_bi.sh <name> <episodes> \"<task>\""
  exit 1
fi

if pgrep -f "preview_live|ffplay" >/dev/null; then
  echo "A camera preview is still running. Stop ./preview_live.sh (Ctrl+C) first."
  exit 1
fi

check_cameras "$BI_TOP_DEV" "$LEFT_WRIST_DEV" "$RIGHT_WRIST_DEV" || exit 1
setup_top_camera
setup_wrist_cameras

run_with_connect_retry python record_safe.py \
  --robot.type="$ROBOT_TYPE" --robot.id=bimanual \
  --robot.left_arm_config.port="$LEFT_FOLLOWER" --robot.right_arm_config.port="$RIGHT_FOLLOWER" \
  --robot.cameras="$BI_CAMERAS" \
  --teleop.type=bi_so_leader --teleop.id=bimanual \
  --teleop.left_arm_config.port="$LEFT_LEADER" --teleop.right_arm_config.port="$RIGHT_LEADER" \
  --display_data=false \
  --dataset.repo_id="tenyyprn/$NAME" \
  --dataset.single_task="$TASK" \
  --dataset.num_episodes="$EPISODES" \
  --dataset.episode_time_s="$EPISODE_TIME" \
  --dataset.reset_time_s="$RESET" \
  --dataset.push_to_hub=false

LATEST="$(ls -td ~/.cache/huggingface/lerobot/tenyyprn/"$NAME"_* | head -1)"
echo
echo "Saved: $LATEST"
