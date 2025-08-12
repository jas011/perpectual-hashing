import cv2
import imagehash
import numpy as np
from PIL import Image
import os
import multiprocessing
from dynamic_playlist import generate_dynamic_hls

FRAME_INTERVAL_SEC = 1
PHASH_THRESHOLD = 5
GROUP_SIZE = 5

def get_video_frames(video_path):
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return fps, total_frames

def extract_and_hash_frame(args):
    video_path, frame_idx, fps = args
    cap = cv2.VideoCapture(video_path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    cap.release()

    if not ret:
        return None

    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img)
    hash_val = imagehash.phash(pil_img)
    timestamp = frame_idx / fps
    return (timestamp, hash_val)

def extract_keyframes_parallel(video_path, interval_sec=1):
    fps, total_frames = get_video_frames(video_path)
    frame_interval = int(fps * interval_sec)
    frame_indices = list(range(0, total_frames, frame_interval))

    print(f"🔁 Extracting {len(frame_indices)} frames from {video_path}...")

    MAX_Processes = max(1, os.cpu_count() // 2)
    args = [(video_path, idx, fps) for idx in frame_indices]

    with multiprocessing.Pool(processes=MAX_Processes) as pool:
        results = pool.map(extract_and_hash_frame, args)

    return [r for r in results if r is not None]

def group_hashes(hashes, group_size=4):
    grouped = []
    segments = []

    for i in range(0, len(hashes), group_size):
        segment = hashes[i:i+group_size]
        if len(segment) == group_size:
            grouped.append(segment)
            start_time = segment[0][0]
            end_time = segment[-1][0]
            segments.append({
                "filename": f"seg_000{i//group_size}.ts",
                "duration": end_time - start_time
            })
    return grouped, segments

def compare_hash_lists(hashes2, hashes1, v1_segments, threshold=5):
    results = []
    match_count = 0
    window_size = 5
    matched_v2_ranges = []
    diff = []

    used_v2_indices = set()

    for k in range(len(hashes1)):
        window_v1 = hashes1[k]
        v1_seg = v1_segments[k]

        best_match = None
        best_time = None

        for i in range(len(hashes2) - window_size):
            if any(j in used_v2_indices for j in range(i, i + window_size)):
                continue

            window_v2 = hashes2[i:i + window_size]
            same = 0
            for (_, h2), (_, h1) in zip(window_v2, window_v1):
                if abs(h2 - h1) <= threshold:
                    same += 1

            if same >= 3:
                best_match = i
                best_time = hashes2[i][0]
                used_v2_indices.update(range(i, i + window_size))
                matched_v2_ranges.append((best_time, best_time + v1_seg["duration"]))
                results.append({
                    "type": "SAME",
                    "v1_segment": v1_seg["filename"],
                    "v2_start": best_time,
                    "v2_end": best_time + v1_seg["duration"]
                })
                match_count += 1
                break

    # Get DIFF segments from unmatched timestamps
    all_timestamps = [t for (t, _) in hashes2]
    diff_ranges = []
    current_start = None

    for idx, t in enumerate(all_timestamps):
        if idx not in used_v2_indices:
            if current_start is None:
                current_start = t
        else:
            if current_start is not None:
                diff_ranges.append((current_start, t))
                current_start = None

    if current_start is not None:
        diff_ranges.append((current_start, all_timestamps[-1]))

    for dr_start, dr_end in diff_ranges:
        diff.append({
            "type": "DIFF",
            "v1_segment": None,
            "v2_start": dr_start,
            "v2_end": dr_end
        })
        results.append({
            "type": "DIFF",
            "v1_segment": None,
            "v2_start": dr_start,
            "v2_end": dr_end
        })

    return results, diff

def main():
    v1 = "fd.mp4"
    v2 = "1234.mp4"

    print("📥 Extracting V1 hashes...")
    h1 = extract_keyframes_parallel(v1)
    hashes1, video1_Segments = group_hashes(h1, group_size=GROUP_SIZE)

    print("📥 Extracting V2 hashes...")
    hashes2 = extract_keyframes_parallel(v2)

    print("🧠 Comparing segments...")
    results, diff = compare_hash_lists(hashes2, hashes1, video1_Segments)

    print("🎬 Generating dynamic HLS...")
    generate_dynamic_hls(
        results,
        v1_dir="./output/v1_segments/",
        v2_path=v2,
        output_dir="./output/v1_seg",
        diff=diff
    )

    print("\n📊 Comparison Results:")
    for r in results:
        print(r)

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
