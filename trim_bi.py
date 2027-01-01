# Build <dataset>_trim: drop each episode's idle start and idle end (works for any number of arms / cameras).
#   start: keep 2 frames before sustained motion begins (see active_span)
#   end:   keep TAIL_S seconds after sustained motion ends (also removes hands that reach in to reset the
#          scene after the arms have stopped)
# Videos are hard-linked, not re-encoded; each episode's video from/to_timestamp is shifted instead.
# Usage: .venv/bin/python trim_bi.py <dataset_dir_name> [tail_seconds]
#   MIN_START="1=5.5,3=2" forces episode 1 to start no earlier than 5.5 s (e.g. to cut a hand seen at the start)
import json, os, shutil, subprocess, sys, numpy as np, pandas as pd
from pathlib import Path

H = Path.home() / ".cache/huggingface/lerobot/tenyyprn"
NAME = sys.argv[1]
TAIL_S = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
SRC, DST = H / NAME, H / f"{NAME}_trim"
assert not DST.exists(), f"{DST} already exists"
DST.mkdir(); (DST / "meta").mkdir()
subprocess.run(["cp", "-al", str(SRC / "videos"), str(DST / "videos")], check=True)
shutil.copy(SRC / "meta/tasks.parquet", DST / "meta/tasks.parquet")
shutil.copy(SRC / "meta/stats.json", DST / "meta/stats.json")
info = json.load(open(SRC / "meta/info.json")); fps = info["fps"]
data_files = sorted((SRC / "data").glob("*/*.parquet")); assert len(data_files) == 1
df = pd.read_parquet(data_files[0])
ep = pd.read_parquet(SRC / "meta/episodes/chunk-000/file-000.parquet")
MIN_START = {int(k): float(v) for k, v in (x.split("=") for x in os.environ.get("MIN_START", "").split(",") if x)}
cams = [c.split("/")[1] for c in ep.columns if c.startswith("videos/") and c.endswith("/from_timestamp")]

def active_span(s, fps):
    """First/last frame of sustained motion. A frame is 'moving' when some joint changes > 3 deg within the next
    0.5 s; motion is 'sustained' when 80% of a 1 s window is moving. This ignores the short jump at the
    start when a follower snaps to its leader, and small nudges of a leader while the scene is being reset."""
    w = int(0.5 * fps); win = int(fps)
    if len(s) <= w + win:
        return 0, len(s)
    moving = np.abs(s[w:] - s[:-w]).max(1) > 3
    frac = np.convolve(moving.astype(float), np.ones(win) / win, mode="valid")  # frac[t] = mean(moving[t:t+win])
    on = np.where(frac >= 0.8)[0]
    if not len(on):
        return 0, len(s)
    first = int(on[0] + np.argmax(moving[on[0]:on[0] + win]))
    last_win = int(on[-1])
    last = last_win + int(np.where(moving[last_win:last_win + win])[0][-1]) + w
    return first, last + 1


parts, cut, idx = [], {}, 0
for e, g in df.groupby("episode_index", sort=True):
    g = g.sort_values("frame_index")
    # start from the leader command (action): at the start of an episode the follower may still snap to the leader
    # pose, which shows up in observation.state but not in the action.
    # end from the follower (observation.state): while resetting the scene the operator may touch a leader, which
    # moves the action more than the follower.
    k0, _ = active_span(np.stack(g["action"].values), fps)
    _, k1 = active_span(np.stack(g["observation.state"].values), fps)
    k0 = max(0, k0 - 2, int(MIN_START.get(e, 0) * fps)); k1 = min(len(g), k1 + int(TAIL_S * fps))
    g = g.iloc[k0:k1].copy(); cut[e] = (k0, k1)
    g["frame_index"] = np.arange(len(g)); g["timestamp"] = (g["frame_index"] / fps).astype("float32")
    g["index"] = np.arange(idx, idx + len(g)); idx += len(g)
    parts.append(g)
out = pd.concat(parts, ignore_index=True)
(DST / "data/chunk-000").mkdir(parents=True)
out.to_parquet(DST / "data/chunk-000/file-000.parquet", index=False)

for i, r in ep.iterrows():
    e = r["episode_index"]; k0, k1 = cut[e]; n = k1 - k0
    start = int(out.index[out["episode_index"] == e][0])
    ep.at[i, "length"] = n
    ep.at[i, "dataset_from_index"] = start; ep.at[i, "dataset_to_index"] = start + n
    for cam in cams:
        f0 = r[f"videos/{cam}/from_timestamp"] + k0 / fps
        ep.at[i, f"videos/{cam}/from_timestamp"] = f0
        ep.at[i, f"videos/{cam}/to_timestamp"] = f0 + n / fps
(DST / "meta/episodes/chunk-000").mkdir(parents=True)
ep.to_parquet(DST / "meta/episodes/chunk-000/file-000.parquet", index=False)
info["total_frames"] = len(out); json.dump(info, open(DST / "meta/info.json", "w"), indent=4)

for e, (k0, k1) in cut.items():
    print(f"ep{e}: keep {k0/fps:.1f}-{k1/fps:.1f}s")
print(f"frames {len(df)} -> {len(out)}")
