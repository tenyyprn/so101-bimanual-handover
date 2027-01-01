#!/usr/bin/env bash
# Continue training a Diffusion Policy (diffusion / diffusion_mr) from an already trained model on a new dataset.
# Usage: ./finetune_diffusion.sh <base_model_dir_under_outputs> <new_dataset_dir_name> [steps] [batch_size]
#   e.g. ./finetune_diffusion.sh diffusion_bi_relay_49_trim bi_air_50_trim 20000
# The policy config (diffusion_mr, 240x320 resize, DDIM 10 steps, horizon 64, n_action_steps) comes from the base model.
# Normalization stats are replaced by the NEW dataset's stats (lerobot_train.py overrides the normalizer stats
# when a pretrained path is given and it is not a resume), so new joint ranges (e.g. arms lifted higher) are covered.
# Output: outputs/<base>_ft_<dataset>/ , log: logs/finetune_<dataset>.log
# Stop Ollama first (sudo systemctl stop ollama): it holds ~62 GB of unified memory.
set -euo pipefail
cd "$(dirname "$0")"

BASE="$1"
DATASET="$2"
STEPS="${3:-20000}"
BATCH="${4:-32}"
BASE_MODEL="outputs/$BASE/checkpoints/last/pretrained_model"
ROOT=~/.cache/huggingface/lerobot/tenyyprn/"$DATASET"
OUT="outputs/${BASE}_ft_${DATASET}"
LOG="logs/finetune_${DATASET}.log"
[ -f "$BASE_MODEL/config.json" ] || { echo "Base model not found: $BASE_MODEL"; exit 1; }
[ -d "$ROOT" ] || { echo "Dataset not found: $ROOT"; exit 1; }
[ ! -e "$OUT" ] || { echo "Output already exists: $OUT"; exit 1; }
mkdir -p logs

HF_HUB_OFFLINE=1 nohup .venv/bin/lerobot-train \
  --policy.path="$BASE_MODEL" --policy.device=cuda --policy.push_to_hub=false \
  --dataset.repo_id="tenyyprn/$DATASET" --dataset.root="$ROOT" \
  --output_dir="$OUT" --job_name="${BASE}_ft_${DATASET}" \
  --steps="$STEPS" --batch_size="$BATCH" --num_workers=8 --log_freq=200 --save_freq=5000 \
  --wandb.enable=false > "$LOG" 2>&1 &

echo "Diffusion Policy fine-tuning started (PID $!). Progress: tail -f $LOG"
