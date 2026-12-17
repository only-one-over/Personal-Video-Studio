from pathlib import Path
from core.cache_manager import ROOT, save
from modules.speech.tts_engine import generate


def build(board, assets, project, models, mix, style):
    from modules.speech.audition import choose

    models = dict(models, usage=project.get("usage", "commercial"))
    models["engine"] = choose(board, models)
    t = 0
    ducks = []
    video, audio, subs = [], [], []
    for shot, (voice, length) in zip(board, generate(board, models)):
        asset = shot["asset"]
        speed = shot.get("speed", 1)
        d = length + mix["pause"] + shot.get("hold", 0)
        start = shot["source_in"]
        end = start + d * speed
        if not 0 <= start < end <= assets[asset]["duration"]:
            raise ValueError(f"Invalid source range {asset} {start}..{end}")
        base = dict(asset=asset, start=t, source_in=start, source_out=end, speed=speed)
        video.append(
            dict(
                **base,
                track=0,
                crop=shot.get("crop", project.get("crop")),
                transition=shot.get("transition", 0),
                zoom=[[0, 1], [d, shot.get("zoom", 1)]],
            )
        )
        if assets[asset]["audio"]:
            audio.append(
                dict(**base, track="game", gain=shot.get("game_gain", mix["game"]))
            )
        onset = t + mix["lead"]
        audio.append(
            dict(
                asset=voice,
                start=onset,
                source_in=0,
                source_out=length,
                track="voice",
                gain=mix["voice"],
            )
        )
        subs.append(dict(start=onset, end=onset + length, text=shot["text"]))
        if "music_factor" in shot and d > 1.8:
            level = shot["music_factor"]
            ducks.extend(
                [
                    [t + 0.42, 1],
                    [t + 0.62, level],
                    [t + d - 0.99, level],
                    [t + d - 0.82, 1],
                ]
            )
        t += d
    if project.get("music"):
        audio.append(
            dict(
                asset=project["music"],
                resource=True,
                track="music",
                start=0,
                source_in=0,
                source_out=t,
                loop=True,
                gain=mix["music"],
                envelope=[
                    [0, 0],
                    [min(0.4, t / 4), 1],
                    *ducks,
                    [t - min(0.8, t / 4), 1],
                    [t, 0],
                ],
            )
        )
    tl = dict(
        version=1,
        speech_engine=models["engine"],
        duration=t,
        title=project.get("title", ""),
        video=video,
        audio=audio,
        subtitles=subs,
        style=style,
    )
    save("planning/timeline.json", tl)
    return tl


def path(c):
    return ROOT / c["asset"] if c.get("resource") else Path(c["asset"])


def duration(c):
    return (c["source_out"] - c["source_in"]) / c.get("speed", 1)


def validate(tl):
    if not tl["video"] or tl["duration"] <= 0:
        raise ValueError("Empty timeline")
    for c in tl["video"] + tl["audio"]:
        if (
            not path(c).is_file()
            or c["start"] < 0
            or c["source_in"] < 0
            or c.get("speed", 1) <= 0
            or duration(c) <= 0
            or c["start"] + duration(c) > tl["duration"] + 0.001
        ):
            raise ValueError(c)
        for points in (c.get("zoom", []), c.get("envelope", [])):
            if any(a[0] >= b[0] for a, b in zip(points, points[1:])):
                raise ValueError(points)
    for s in tl["subtitles"]:
        if not 0 <= s["start"] < s["end"] <= tl["duration"]:
            raise ValueError(s)


def curve(points, var):
    result = str(points[-1][1])
    for (a, x), (b, y) in reversed(list(zip(points, points[1:]))):
        result = f"if(lt({var},{b}),{x}+({y - x})*max(0,{var}-{a})/{b - a},{result})"
    return result
