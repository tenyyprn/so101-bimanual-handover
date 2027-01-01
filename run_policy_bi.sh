#!/usr/bin/env bash
# Run a trained bimanual policy on both followers (autonomous, no leaders, no recording).
# Usage: ./run_policy_bi.sh <model> [seconds]
#   e.g. ./run_policy_bi.sh bi_relay_19_trim 45        (-> outputs/act_bi_relay_19_trim)
#        ./run_policy_bi.sh diffusion_bi_relay_19_trim  (-> outputs/diffusion_bi_relay_19_trim)
# Ctrl+C to stop — support both followers, torque turns off.
# Do not run while a model is training on the GPU (slow inference makes the motion jerky).
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
source ./cameras.sh   # check_cameras, run_with_connect_retry
source ./bimanual.sh  # ports, BI_CAMERAS, setup_*_camera

MODEL="$1"
SECONDS_TO_RUN="${2:-45}"
TASK="${TASK:-Left arm places the sponge on the handover spot, right arm puts it in the box}"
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

EXTRA=()
# ACT: SMOOTH=1 enables temporal ensembling (smoother, slower); CHUNK=<n> executes n actions per plan.
if grep -q '"type": "act"' "$POLICY/config.json"; then
  [ "${SMOOTH:-0}" = "1" ] && EXTRA+=(--policy.n_action_steps=1 --policy.temporal_ensemble_coeff=0.01)
  [ -n "${CHUNK:-}" ] && EXTRA+=(--policy.n_action_steps="$CHUNK")
fi

run_with_connect_retry lerobot-rollout \
  --strategy.type=base \
  --policy.path="$POLICY" \
  --robot.type=bi_so_follower --robot.id=bimanual \
  --robot.left_arm_config.port="$LEFT_FOLLOWER" --robot.right_arm_config.port="$RIGHT_FOLLOWER" \
  --robot.left_arm_config.max_relative_target=10 --robot.right_arm_config.max_relative_target=10 \
  --robot.cameras="$BI_CAMERAS" \
  --task="$TASK" \
  --duration="$SECONDS_TO_RUN" \
  "${EXTRA[@]}"
