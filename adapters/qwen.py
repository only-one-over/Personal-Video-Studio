import subprocess, wave
from pathlib import Path
from core.cache_manager import ROOT, stamp, key


def synthesize(text, cfg):
    preset = ROOT / cfg["preset"]
    model = next((ROOT / "models/speech").glob("*base*q8*.gguf"))
    target = Path("generated/voice") / (
        key(text, stamp(preset), stamp(model), cfg["reference"], cfg["seed"]) + ".wav"
    )
    if not target.exists():
        temp = target.with_suffix(".part.wav")
        with (ROOT / "logs/pipeline/qwen.log").open("a") as log:
            subprocess.run(
                [
                    ROOT / "tools/audio/audiocpp_cli.exe",
                    "--task",
                    "clon",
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
                    "--voice-ref",
                    preset,
                    "--reference-text",
                    cfg["reference"],
                    "--seed",
                    str(cfg["seed"]),
                    "--out",
                    temp,
                ],
                stdout=log,
                stderr=log,
                check=True,
                timeout=240,
            )
        with wave.open(str(temp)) as w:
            seconds = w.getnframes() / w.getframerate()
            if not 0.35 < seconds < max(6, len(text) * 0.6):
                raise ValueError((text, seconds))
        temp.replace(target)
    return str(target)


SPEAKERS = (
    "Dylan",
    "Eric",
    "Uncle_Fu",
    "Vivian",
    "Serena",
    "Ryan",
    "Aiden",
    "Ono_Anna",
    "Sohee",
)


def custom_voice(text, cfg):
    speaker = cfg["speaker"]
    if speaker not in SPEAKERS:
        raise ValueError(f"Invalid CustomVoice speaker: {speaker}")
    model = ROOT / "models/speech/qwen3-tts-12hz-1.7b-customvoice-q8_0.gguf"
    instruction = cfg.get("emotion") or ""
    token = key(text, stamp(model), speaker, instruction, cfg["seed"])
    target = Path("generated/voice/customvoice") / f"{speaker}-{token}.wav"
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".part.wav")
    cmd = [
        ROOT / "tools/audio/audiocpp_cli.exe",
        "--task",
        "tts",
        "--family",
        "qwen3_tts",
        "--backend",
        "vulkan",
        "--device",
        "0",
        "--model",
        model,
        "--language",
        "Chinese",
        "--voice-id",
        speaker.lower(),
        "--text",
        text,
        "--seed",
        str(cfg["seed"]),
        "--out",
        tmp,
    ]
    if instruction:
        cmd.extend(["--instruct", instruction])
    with (ROOT / "logs/pipeline/customvoice.log").open("a") as log:
        subprocess.run(cmd, check=True, timeout=240, stdout=log, stderr=log)
    with wave.open(str(tmp)) as w:
        seconds = w.getnframes() / w.getframerate()
        if not 0.25 < seconds < max(7, len(text) * 0.75):
            raise ValueError((text, seconds))
    tmp.replace(target)
    return target
