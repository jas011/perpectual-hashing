def parse_m3u8(path):
    segments = []
    current_time = 0.0

    with open(path, 'r') as f:
        lines = f.readlines()

    for i in range(len(lines)):
        line = lines[i].strip()

        if line.startswith("#EXTINF"):
            duration = float(line.split(":")[1].rstrip(','))
            filename = lines[i + 1].strip()
            segments.append({
                "filename": filename,
                "duration": duration,
                "start": current_time,
                "end": current_time + duration
            })
            current_time += duration

    return segments

def parse_m3u8Chunk(path):
    segments = []
    current_time = 0.0
    Lines = []

    with open(path, 'r') as f:
        lines = f.readlines()

    for i in range(len(lines)):
        line = lines[i].strip()

        if line.startswith("#EXTINF"):
            Lines.append(line)
            Lines.append(lines[i + 1].strip())
            duration = float(line.split(":")[1].rstrip(','))
            filename = lines[i + 1].strip()
            segments.append({
                "filename": filename,
                "duration": duration,
                "start": current_time,
                "end": current_time + duration
            })
            current_time += duration

    return segments,Lines


def parse_m3u8List(path):
    segments = {}
    current_time = 0.0
    Lines = []

    with open(path, 'r') as f:
        lines = f.readlines()

    for i in range(len(lines)):
        line = lines[i].strip()

        if line.startswith("#EXTINF"):
            Lines.append(line)
            Lines.append(lines[i + 1].strip())
            filename = lines[i + 1].strip()
            segments[filename] = Lines
            Lines = []            

    return segments




   
