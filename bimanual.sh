# Serial ports of the bimanual SO101 setup (source this file).
# Followers run on 12 V, leaders on 5 V (Present_Voltage ~120 vs ~48).
LEFT_FOLLOWER=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B7B014901-if00
LEFT_LEADER=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B7B014960-if00
RIGHT_FOLLOWER=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79082923-if00
RIGHT_LEADER=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79082958-if00

# Cameras. Both wrist cameras are Inno-Maker U20CAM with the SAME serial (SN0001), so /dev/v4l/by-id cannot tell
# them apart: they are addressed by USB port (by-path). Keep each wrist camera in its current port.
# 2026-12-06: the wrist-camera hub moved to its own USB root (USB-C adapter), so the top camera no longer shares
# bandwidth with them (640x480 on all three now also runs at ~30 fps). Re-identified by covering the right lens
# (right 153 -> 47-60, left unchanged 57).
# Re-plugging the hub changes these port numbers: then re-check with ls -l /dev/v4l/by-path/ and cover a lens again.
# Wrist cameras run at 640x360 because the 49 demos and the models so far were made at 640x360 (before the
# adapter, 640x480 left the third camera with no bandwidth). New datasets may switch them to 640x480.
BI_TOP_DEV=/dev/v4l/by-id/usb-046d_HD_Pro_Webcam_C920-video-index0
LEFT_WRIST_DEV=/dev/v4l/by-path/platform-NVDA8000:01-usb-0:1.3:1.0-video-index0
RIGHT_WRIST_DEV=/dev/v4l/by-path/platform-NVDA8000:01-usb-0:1.1:1.0-video-index0
BI_CAMERAS="{ top: {type: opencv, index_or_path: $BI_TOP_DEV, width: 640, height: 480, fps: 30, fourcc: MJPG}, left_wrist: {type: opencv, index_or_path: $LEFT_WRIST_DEV, width: 640, height: 360, fps: 30, fourcc: MJPG}, right_wrist: {type: opencv, index_or_path: $RIGHT_WRIST_DEV, width: 640, height: 360, fps: 30, fourcc: MJPG} }"

# Keep the wrist cameras near 30 fps in dim light (the setting resets when a camera is re-plugged).
setup_wrist_cameras() {
  local dev
  for dev in "$LEFT_WRIST_DEV" "$RIGHT_WRIST_DEV"; do
    v4l2-ctl -d "$dev" -c exposure_dynamic_framerate=0 2>/dev/null || true
  done
}

# Top camera digital zoom 1.2x: crops the room behind the arms and the fixed leaders at the bottom-right corner.
# Chosen 2026-12-05 after fixing the arms; resets when the camera is re-plugged, so call this before recording.
# 2026-12-31: 1.0x (100) for the air handover — the pick area, the raised handover point and the box must all be in view.
BI_TOP_ZOOM=100
setup_top_camera() {
  v4l2-ctl -d "$BI_TOP_DEV" -c zoom_absolute="$BI_TOP_ZOOM" -c pan_absolute=0 -c tilt_absolute=0 2>/dev/null || true
}
