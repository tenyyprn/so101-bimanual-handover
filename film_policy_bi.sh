#!/usr/bin/env bash
# Run a trained bimanual policy autonomously AND record it (top + both wrist cameras, joint data) for evaluation.
# Usage: ./film_policy_bi.sh <model> <clip_name> [episodes] [seconds]
#   e.g. ./film_policy_bi.sh bi_relay_19_trim act19 1 90
# Saved to ~/.cache/huggingface/lerobot/tenyyprn/rollout_<clip_name>_<timestamp>/
# Between episodes the arms return to their start pose and wait (reset 30 s): re-place the sponge.
# Keys: -> end episode early, <- discard and redo, Esc stop. Ctrl+C: support both arms, torque turns off.
# Wrist videos show the room: never use them in public material (make_demo-style clips use the top camera only).
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
source ./cameras.sh   # check_cameras, run_with_connect_retry
source ./bimanual.sh  # ports, BI_CAMERAS, setup_*_camera

MODEL="$1"
CLIP="$2"
EPISODES="${3:-1}"
SECONDS_TO_RUN="${4:-90}"
TASK="${TASK:-Left arm places the sponge on the handover spot, right arm puts it in the box}"
[[ "$CLIP" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "clip_name: letters, digits, _ and - only"; exit 1; }
if [ -d "outputs/$MODEL" ]; then RUN_DIR="outputs/$MODEL"; else RUN_DIR="outputs/act_$MODEL"; fi
POLICY="$RUN_DIR/checkpoints/${CKPT:-last}/pretrained_model"
[ -f "$POLICY/config.json" ] || { echo "Model not found: $POLICY"; exit 1; }

if pgrep -f "preview_live|ffplay" >/dev/null; then
  echo "A camera preview is still running. Stop ./preview_live.sh (Ctrl+C) first."
  exit 1
fi
check_cameras "$BI_TOP_DEV" "$LEFT_WRIST_DEV" "$RIGHT_WRIST_DEV" || exit 1
setup_top_camera
setup_wrist_cameras

ROBOT_TYPE=bi_so_follower

EXTRA=()
if grep -q '"type": "act"' "$POLICY/config.json"; then
  [ "${SMOOTH:-0}" = "1" ] && EXTRA+=(--policy.n_action_steps=1 --policy.temporal_ensemble_coeff=0.01)
fi
# CHUNK=<n>: execute n actions of each predicted chunk before re-planning (ACT and DP).
# DP default 16 (~0.5 s); larger = commits to one target longer (less dithering), but corrects later.
# DP limit: horizon - n_obs_steps + 1 (64 - 2 + 1 = 63).
[ -n "${CHUNK:-}" ] && EXTRA+=(--policy.n_action_steps="$CHUNK")

# rollout_safe.py = lerobot-rollout + bus dropout retry + skip of empty episodes.
run_with_connect_retry python rollout_safe.py \
  --strategy.type=episodic \
  --policy.path="$POLICY" \
  --robot.type="$ROBOT_TYPE" --robot.id=bimanual \
  --robot.left_arm_config.port="$LEFT_FOLLOWER" --robot.right_arm_config.port="$RIGHT_FOLLOWER" \
  --robot.left_arm_config.max_relative_target=10 --robot.right_arm_config.max_relative_target=10 \
  --robot.cameras="$BI_CAMERAS" \
  --dataset.repo_id="tenyyprn/rollout_$CLIP" \
  --dataset.single_task="$TASK" \
  --dataset.num_episodes="$EPISODES" \
  --dataset.episode_time_s="$SECONDS_TO_RUN" \
  --dataset.reset_time_s=30 \
  --dataset.push_to_hub=false \
  "${EXTRA[@]}"

LATEST="$(ls -td ~/.cache/huggingface/lerobot/tenyyprn/rollout_"$CLIP"_* 2>/dev/null | head -1)"
echo
echo "Saved: $LATEST"
