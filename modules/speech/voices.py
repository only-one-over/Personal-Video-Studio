import contextlib, msvcrt, os, subprocess, time, wave
from pathlib import Path
from adapters import breeze, qwen
from core.cache_manager import ROOT, key, save, stamp
from adapters.ffmpeg.tools import run


def select(cfg):
    name = cfg.get("engine", "qwen")
    if name not in ("qwen", "breeze", "melo", "auto"):
        raise ValueError("Unknown speech engine " + str(name))
    if cfg.get("speaker") and (name != "qwen" or cfg.get("design")):
        raise ValueError("CustomVoice requires engine=qwen and no design")
    allowed = cfg.get("usage") in ("research", "noncommercial")
    if name == "breeze" and not allowed:
        raise PermissionError(
            "Breeze requires explicit research or noncommercial usage"
        )
    if name == "auto":
        name = cfg.get("preferred", "qwen") if allowed else "qwen"
        if name not in ("breeze", "qwen"):
            raise ValueError("Invalid preferred engine")
    return name


@contextlib.contextmanager
def exclusive():
    with (ROOT / "cache/speech.lock").open("a+b") as lock:
        for _ in range(600):
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                time.sleep(1)
            else:
                break
        else:
            raise TimeoutError("Speech GPU busy")
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def restricted(path):
    p = Path(path).resolve()
    return (
        "breeze-nc" in [x.lower() for x in p.parts]
        or p.with_suffix(".breeze-nc.json").exists()
    )


def guard(tl, usage):
    if usage not in ("research", "noncommercial") and (
        tl.get("speech_engine") == "breeze"
        or any(restricted(c["asset"]) for c in tl["audio"])
    ):
        raise PermissionError(
            "Non-commercial speech in project. Rebuild the timeline with Qwen."
        )


def render_voice(text, cfg, preset=None):
    name = select(cfg)
    if name == "qwen" and preset and restricted(preset):
        raise PermissionError("Do not reuse Breeze presets with Qwen")
    if name == "qwen" and preset and not cfg.get("emotion"):
        return Path(qwen.synthesize(text, dict(cfg, preset=str(preset))))
    model = (
        breeze.MODEL
        if name == "breeze"
        else next(
            (ROOT / "models/speech").glob(
                "*voicedesign*.gguf" if not preset else "*base*q8*.gguf"
            )
        )
    )
    folder = Path("generated/voice") / ("breeze-nc" if name == "breeze" else "qwen")
    folder.mkdir(parents=True, exist_ok=True)
    token = key(
        text,
        stamp(model),
        stamp(preset) if preset else cfg["design"],
        cfg.get("reference"),
        cfg.get("emotion"),
        cfg["seed"],
    )
    target = folder / (token + ".wav")
    if not target.exists():
        temp = target.with_suffix(".part.wav")
        if name == "breeze":
            cmd = breeze.command(text, temp, cfg, preset)
        else:
            cmd = [
                ROOT / "tools/audio/audiocpp_cli.exe",
                "--task",
                "clon" if preset else "vdes",
                "--family",
                "qwen3_tts",
                "--backend",
                "vulkan",
                "--device",
                "0",
                "--model",
                model,
                "--text",
                text,
                "--language",
                "Chinese",
                "--seed",
                str(cfg["seed"]),
                "--out",
                temp,
            ]
            if preset:
                cmd += ["--voice-ref", preset, "--reference-text", cfg["reference"]]
            else:
                cmd += ["--instruct", cfg["design"] + "。" + cfg.get("emotion", "")]
        with (ROOT / f"logs/pipeline/{name}.log").open("a") as log:
            subprocess.run(
                cmd,
                check=True,
                timeout=300,
                stdout=log,
                stderr=log,
                env=dict(os.environ, GGML_VK_VISIBLE_DEVICES="0"),
            )
        with wave.open(str(temp)) as w:
            if not 0.25 < w.getnframes() / w.getframerate() < max(7, len(text) * 0.75):
                raise ValueError("Unexpected voice duration")
        temp.replace(target)
    return target


def speak(text, cfg):
    name = select(cfg)
    rate = float(cfg.get("rate", 1))
    if not 0.5 <= rate <= 2:
        raise ValueError("Speech rate must be 0.5–2")
    with exclusive():
        if cfg.get("speaker"):
            audio = qwen.custom_voice(text, cfg)
        else:
            if not cfg.get("reference"):
                raise ValueError("Missing reference transcript")
            if cfg.get("design"):
                preset = render_voice(
                    cfg["reference"], dict(cfg, emotion=cfg.get("design_emotion", ""))
                )
            else:
                preset = ROOT / cfg["preset"]
            audio = render_voice(text, cfg, preset.resolve())
        # Base cloning has no style prompt. Use modest pitch and tempo changes for labelled emotions.
        pitch = 1
        if name == "qwen" and not cfg.get("speaker") and cfg.get("emotion"):
            pitch, tempo = {
                "开心": (1.035, 1.04),
                "兴奋": (1.05, 1.07),
                "平静": (1, 0.96),
                "低落": (0.965, 0.92),
                "严肃": (0.975, 0.96),
                "自然": (1, 1),
            }[cfg["emotion"]]
            rate *= tempo
        if rate != 1 or pitch != 1:
            dst = audio.with_name(key(stamp(audio), rate, pitch) + ".wav")
            if not dst.exists():
                tmp = dst.with_suffix(".part.wav")
                run(
                    "-i",
                    audio,
                    "-af",
                    f"aresample=24000,asetrate={round(24000 * pitch)},aresample=24000,atempo={rate / pitch}",
                    tmp,
                )
                tmp.replace(dst)
            audio = dst
        if name == "breeze":
            save(
                audio.with_suffix(".breeze-nc.json"),
                dict(
                    engine=name, usage="research/noncommercial", model=str(breeze.MODEL)
                ),
            )
        return str(audio)
