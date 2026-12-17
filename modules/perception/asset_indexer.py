from pathlib import Path
import cv2
from scenedetect import detect, ContentDetector
from adapters.ffmpeg.tools import probe
from core.cache_manager import save, stamp, key, read


def analyze(interval):
    assets = {}
    scenes = []
    for p in sorted(Path("input/videos").glob("*")):
        if p.suffix.lower() not in {".mp4", ".mov", ".mkv", ".avi", ".webm"}:
            continue
        uid = key(stamp(p), interval)
        cache = Path("workspace/cache") / (uid + ".json")
        if cache.exists() and all(
            Path(x["image"]).exists() for x in read(cache)["samples"]
        ):
            item = read(cache)
        else:
            info = probe(p)
            duration = float(info["format"]["duration"])
            cuts = detect(str(p), ContentDetector(), start_in_scene=True)
            item = dict(
                duration=duration,
                audio=any(s["codec_type"] == "audio" for s in info["streams"]),
                samples=[],
                cuts=[[a.get_seconds(), b.get_seconds()] for a, b in cuts],
            )
            cap = cv2.VideoCapture(str(p))
            times = set(range(0, int(duration), interval)) | {
                round((a + b) / 2, 2) for a, b in item["cuts"]
            }
            for i, t in enumerate(sorted(times)):
                cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
                ok, frame = cap.read()
                if not ok:
                    continue
                img = cv2.resize(
                    frame, (512, round(512 * frame.shape[0] / frame.shape[1]))
                )
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                path = f"analysis/thumbnails/{uid}-{i}.jpg"
                cv2.imwrite(path, img)
                item["samples"].append(
                    dict(
                        asset=p.as_posix(),
                        time=t,
                        image=path,
                        sharpness=round(cv2.Laplacian(gray, cv2.CV_64F).var(), 1),
                        brightness=round(gray.mean(), 1),
                    )
                )
            cap.release()
            save(cache, item)
        assets[p.as_posix()] = item
        scenes.extend(item["samples"])
    if not assets:
        raise ValueError("No input videos")
    save("analysis/assets.json", assets)
    save("analysis/scenes.json", scenes)
    return assets
