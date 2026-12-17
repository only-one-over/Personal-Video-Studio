from core.timeline import path, duration, curve
from adapters.ffmpeg.tools import run


def mix(tl, target,normalize=True):
    inputs, filters, labels = [], [], []
    for i, c in enumerate(tl["audio"]):
        if c.get("loop"):
            inputs += ["-stream_loop", "-1"]
        inputs += [
            "-ss",
            c["source_in"],
            "-t",
            c["source_out"] - c["source_in"],
            "-i",
            path(c),
        ]
        d = duration(c)
        env = curve(c.get("envelope", [[0, 1]]), "t")
        delay = round(c["start"] * 1000)
        filters.append(
            f"[{i}:a]aresample=48000,asetpts=PTS-STARTPTS,atempo={c.get('speed', 1)},volume='{c['gain']}*({env})':eval=frame,afade=in:d=0.012,afade=out:st={max(0, d - 0.035)}:d=0.035,adelay={delay}:all=1[a{i}]"
        )
        labels.append(f"[a{i}]")
    filters.append(
        "".join(labels)
        + f"amix=inputs={len(labels)}:normalize=0,apad,atrim=duration={tl['duration']},loudnorm=I=-16:TP=-2:LRA=9"
    )
    if not normalize: filters[-1]=filters[-1].split(",loudnorm")[0]
    run(*inputs, "-filter_complex", ";".join(filters), "-ar", 48000, "-ac", 2, target)
