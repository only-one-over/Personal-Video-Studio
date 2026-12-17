import cv2, subprocess, re
from adapters.ffmpeg.tools import probe
from core.cache_manager import save


def inspect(path, tl, mode):
    info = probe(path)
    actual = float(info["format"]["duration"])
    if abs(actual - tl["duration"]) > 0.1 or not {"video", "audio"} <= {
        s["codec_type"] for s in info["streams"]
    }:
        raise ValueError("Unexpected duration or missing stream")
    log = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(path),
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stderr.decode(errors="replace")
    values = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
    if not values or not peak:
        raise ValueError("Missing loudness measurement")
    cap = cv2.VideoCapture(str(path))
    black = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        if img[::16, ::16].mean() < 6:
            black.append(int(cap.get(1)) - 1)
    cap.release()
    report = dict(
        seconds=actual,
        integrated_lufs=float(values[-1]),
        peak_db=float(peak[-1]),
        black_frames=black,
    )
    save(f"reports/{mode}.json", report)
    print(report)
    if report["peak_db"] >= 0 or report["integrated_lufs"] < -30:
        raise ValueError("Check audio")
