from pathlib import Path
from core.timeline import path, duration, curve, validate
from core.cache_manager import key, stamp
from modules.audio.audio_mixer import mix
from modules.subtitles.subtitle_style import export
from adapters.ffmpeg.tools import run, probe


def compose(tl, size, audio, out):
    w, h, fps, crf = size
    args = []
    graph = [f"color=black:s={w}x{h}:r={fps}:d={tl['duration']}[b0]"]
    for i, c in enumerate(sorted(tl["video"], key=lambda c: c["track"])):
        start = round(c["start"] * fps) / fps
        d = round((c["start"] + duration(c)) * fps) / fps - start
        args += [
            "-ss",
            c["source_in"],
            "-t",
            c["source_out"] - c["source_in"],
            "-i",
            path(c),
        ]
        src = next(s for s in probe(path(c))["streams"] if s["codec_type"] == "video")
        x, y, cw, ch = c.get("crop") or (0, 0, src["width"], src["height"])
        if (
            min(x, y) < 0
            or min(cw, ch) <= 0
            or x + cw > src["width"]
            or y + ch > src["height"]
        ):
            raise ValueError(c)
        left, top, width = c.get("box", [0, None, 1])
        width = 2 * round(width * w / 2)
        height = 2 * round(width * ch / cw / 2)
        pos = round(top * h) if top is not None else round(0.46 * h - height / 2)
        z = curve(c.get("zoom", [[0, 1]]), f"on/{fps}")
        entry = f"[{i}:v]setpts=(PTS-STARTPTS)/{c.get('speed', 1)},fps={fps},crop={cw}:{ch}:{x}:{y},scale={width * 2}:-2,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={width}x{height}:fps={fps},setsar=1,eq=saturation={tl['style']['saturation']},tpad=stop_mode=clone:stop_duration=0.2,trim=duration={d}"
        if c["track"] == 0:
            graph.extend(
                [
                    entry + " ,split[fg][bg]",
                    f"[bg]scale=54:96,boxblur=5:2,lut=y=val*0.29,eq=saturation=0.46,scale={w}:{h}[blur]",
                ]
            )
            layer = f"[blur][fg]overlay={round(left * w)}:{pos}:shortest=1"
            left = pos = 0
        else:
            layer = entry
        fade = c.get("transition", 0)
        if fade:
            layer += f",fade=in:d={fade},fade=out:st={d - fade}:d={fade}"
        graph.append(layer + f",setpts=PTS+{start}/TB[v{i}]")
        graph.append(
            f"[b{i}][v{i}]overlay={round(left * w)}:{pos}:eof_action=pass:enable='gte(t,{start - 0.00001})*lt(t,{start + d - 0.00001})'[b{i + 1}]"
        )
    effect="ass=generated/subtitles/main.ass" if audio else "null"
    graph.append(f"[b{i + 1}]{effect}[out]")
    codec=["h264_nvenc","-preset","p7","-tune","hq","-rc","vbr","-cq",crf,"-b:v","0"] if w>=540 else ["libx264","-crf",crf,"-preset","fast"]
    run(
        *args,
        *(["-i",audio] if audio else []),
        "-filter_complex_threads",
        4,
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[out]",
        *(["-map",f"{i + 1}:a","-c:a","aac","-b:a","192k"] if audio else ["-an"]),
        "-c:v",*codec,"-pix_fmt","yuv420p",
        "-movflags",
        "+faststart",
        "-t",
        tl["duration"],
        out,
    )


def render(tl, size, mode):
    validate(tl)
    export(tl)

    def stamps(kind):
        return [stamp(path(c)) for c in tl[kind]]

    audio = Path("workspace/cache") / (
        key(
            tl["audio"],
            tl["duration"],
            stamps("audio"),
            stamp(mix.__code__.co_filename),
        )
        + ".wav"
    )
    if not audio.exists():
        tmp = audio.with_suffix(".part.wav")
        mix(tl, tmp)
        tmp.replace(audio)
    out = Path(
        "preview/preview.mp4" if mode == "preview" else "output/videos/final.mp4"
    )
    tag = Path("workspace/cache") / (mode + ".txt")
    signature = key(
        tl,
        size,
        stamps("video"),
        stamp(audio),
        stamp(__file__),
        Path("generated/subtitles/main.ass").read_bytes(),
    )
    if not out.exists() or not tag.exists() or tag.read_text() != signature:
        tmp = out.with_suffix(".part.mp4")
        compose(tl, size, audio, tmp)
        tmp.replace(out)
        tag.write_text(signature)
    print(out.resolve())
    return out
