import json, cv2
from core.cache_manager import ROOT, Path, read, save
from adapters.vision import ask


def prompt(*roles):
    return (
        "\n".join(
            (ROOT / "prompts" / f"{role}.md").read_text(encoding="utf8")
            for role in roles
        )
        + "\n"
        + Path("brief.md").read_text(encoding="utf-8-sig")
    )


def check(board):
    assets = read("analysis/assets.json")
    if not board or len(board) > 100:
        raise ValueError("Invalid shot count")
    for c in board:
        if (
            c["asset"] not in assets
            or not 0 <= float(c["source_in"]) < assets[c["asset"]]["duration"]
            or not isinstance(c["text"], str)
            or not 0 < len(c["text"]) <= 120
        ):
            raise ValueError(c)
        c["source_in"] = float(c["source_in"])
    target = Path("planning/storyboard.json")
    if target.exists():
        save("planning/storyboard.previous.json", read(target))
    save(target, board)


def direct(cfg, options):
    assets=read("analysis/assets.json")
    frames = [x for x in read("analysis/scenes.json") if 12 < x["brightness"] < 248 and x["time"]+3<assets[x["asset"]]["duration"]]
    n = min(len(frames), options["max_images"])
    if not n:
        raise ValueError("No usable frames")
    frames = [frames[round(i * (len(frames) - 1) / max(n - 1, 1))] for i in range(n)]
    meta = [(x["asset"], x["time"], x["sharpness"]) for x in frames]
    rules=(ROOT/"third_party/FireRed-OpenStoryline/prompts/tasks/generate_script/zh/system.md").read_text(encoding="utf8").split("# 创作原则")[-1].split("3. **")[0]
    response = ask(
        cfg,
        rules+prompt("director", "scriptwriter", "editor") + '\nReturn {"concept":"...", "shots":[{"asset":"...","source_in":0,"text":"..."}]}. Use only listed asset and timestamps. Frames in order (asset,time,sharpness):' + json.dumps(meta),
        [x["image"] for x in frames],
    )
    save("planning/concept.json", response)
    unique=[]
    for c in response["shots"]:
        if any(c["text"]==x["text"] or (c["asset"],c["source_in"])==(x["asset"],x["source_in"]) for x in unique):continue
        unique.append({k:c[k] for k in ("asset","source_in","text")})
    check(unique)


def review(cfg, options):
    board = read("planning/storyboard.json")
    tl = read("planning/timeline.json")
    cap = cv2.VideoCapture("preview/preview.mp4")
    images = []
    for i, s in enumerate(tl["subtitles"][: options["max_images"]]):
        cap.set(cv2.CAP_PROP_POS_MSEC, 500 * (s["start"] + s["end"]))
        ok, img = cap.read()
        if not ok:
            raise ValueError("Missing preview frame")
        p = f"reports/frame-{i}.jpg"
        cv2.imwrite(p, img)
        images.append(p)
    cap.release()
    answer = ask(
        cfg, prompt("reviewer") + json.dumps(board, ensure_ascii=False), images
    )
    save("reports/review.json", answer)
    if not answer["fixes"]:
        return False
    for fix in answer["fixes"]:
        i = fix["index"]
        if not 0 <= i < len(images):
            raise ValueError(fix)
        for k in ("source_in", "text"):
            if k in fix:
                board[i][k] = fix[k]
    if board==read("planning/storyboard.json"):return False
    if len(set(c["text"] for c in board))!=len(board):return False
    check(board)
    return True
