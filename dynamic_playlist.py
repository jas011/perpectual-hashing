import os
import math
import subprocess
from shutil import copyfile
from m3u8 import parse_m3u8Chunk,parse_m3u8List
import numpy as np

SegmentMap = {}


def format_duration(seconds):
    return f"{seconds:.6f}"


def extract_diff_segments(diff, v2_path, output_dir, i):
    os.makedirs(output_dir, exist_ok=True)
    start = diff["v2_start"]
    end = diff["v2_end"]
    duration = end - start

    output_ts = f"{output_dir}/v2_seg{i}.ts"
    output_m3u8 = f"{output_dir}/v2_seg{i}.m3u8"

    cmd = [
        "ffmpeg",
        "-ss", str(start),
        "-t", str(duration),
        "-i", v2_path,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-g", "48",
        "-keyint_min", "48",
        "-sc_threshold", "0",
        "-c:a", "aac",
        "-hls_time", "4",
        "-hls_list_size", "0",
        "-f", "hls",
        output_m3u8
    ]

    subprocess.run(cmd, check=True)
    SegmentMap[start] = output_m3u8




def create_final_playlist(playlist_path):
    out = "output/v2"
    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:3",
        "#EXT-X-TARGETDURATION:4",
        "#EXT-X-MEDIA-SEQUENCE:0",
    ]
    os.makedirs(out, exist_ok=True)
    
    listing = parse_m3u8List("output/v1_segments/seg_000.m3u8")

    sorted_keys = sorted(SegmentMap.keys())  # sorted timeline order
    last_source = None  # to detect source change

    for d in sorted_keys:
        seg_path = SegmentMap[d]

        # Determine current source type (original or v2)
        source_type = "original" if seg_path.endswith(".ts") else "v2"

        # Detect source switch → insert discontinuity
        if last_source and last_source != source_type:
            lines.append("#EXT-X-DISCONTINUITY")
        print(listing,seg_path)
        if seg_path.endswith(".ts"):
            
            for l in listing[seg_path]:
                lines.append(l)
        else:
            segments, m3u8_lines = parse_m3u8Chunk(seg_path)
            for l in m3u8_lines:
                lines.append(l)

        last_source = source_type

    lines.append("#EXT-X-ENDLIST")

    with open(playlist_path, "w") as f:
        f.write("\n".join(lines))

    print(f"✅ Final playlist created at: {playlist_path}")





# === MAIN DRIVER FUNCTION ===
def generate_dynamic_hls(results, v1_dir, v2_path, output_dir,diff):
    

    for seg in results:
        print(seg)
        SegmentMap[seg["v2_start"]] = seg["v1_segment"]
    for i in range(len(diff)):
        out = output_dir+str(i)
        os.makedirs(out, exist_ok=True)
        print("📦 Step 1: Extracting DIFF segments...")
        extract_diff_segments(diff[i], v2_path, out,i)
        
    print(SegmentMap);

    # print("📁 Step 2: Copying SAME segments...")
    # copy_same_segments(segment_map, v1_dir, output_dir)

    # print("📝 Step 3: Generating final playlist...")
    os.makedirs("output/v2/", exist_ok=True)
    playlist_path = os.path.join( "output/v2/", "final_playlist.m3u8")
    create_final_playlist(playlist_path)
