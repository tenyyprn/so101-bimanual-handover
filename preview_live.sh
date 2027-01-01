#!/usr/bin/env bash
# Live framing check without a video window: saves the latest camera frame to review/live_<camera>.jpg twice a second.
# Open that JPEG in VS Code (it refreshes when the file changes); Claude can read the same file. Ctrl+C to stop.
# Stop it before teleop/recording (it holds the camera).
# Usage: ./preview_live.sh [top|left_wrist|right_wrist]   (default: top)
set -euo pipefail
cd "$(dirname "$0")"
source ./bimanual.sh
CAM="${1:-top}"
case "$CAM" in
  top)         DEV=$BI_TOP_DEV; W=640; H=480 ;;
  left_wrist)  DEV=$LEFT_WRIST_DEV; W=640; H=360 ;;
  right_wrist) DEV=$RIGHT_WRIST_DEV; W=640; H=360 ;;
  *) echo "Usage: ./preview_live.sh [top|left_wrist|right_wrist]"; exit 1 ;;
esac
[ -e "$DEV" ] || { echo "Camera not found: $DEV"; exit 1; }
mkdir -p review
OUT="review/live_$CAM.jpg"
echo "Writing $OUT twice a second. Open it in VS Code. Ctrl+C to stop."
exec .venv/bin/python - "$DEV" "$W" "$H" "$OUT" <<'PY'
import cv2, os, sys, time
dev, w, h, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
cap = cv2.VideoCapture(dev, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG")); cap.set(3, w); cap.set(4, h)
last = 0.0
while True:
    ok, frame = cap.read()  # keep reading at full rate so the saved frame is current
    if ok and time.time() - last > 0.5:
        cv2.imwrite(out + ".tmp.jpg", frame); os.replace(out + ".tmp.jpg", out)  # atomic: readers never see half a file
        last = time.time()
PY
