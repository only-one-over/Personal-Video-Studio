import wave
from core.cache_manager import ROOT, key, stamp
from adapters.melo.tts import speak
from modules.speech import voices


def generate(board, config):
    engine = voices.select(config)
    for shot in board:
        if "recording" in shot:
            path = shot["recording"]
            if voices.restricted(path) and config.get("usage") not in (
                "research",
                "noncommercial",
            ):
                raise PermissionError("Restricted recording")
        elif engine in ("breeze", "qwen"):
            options = {
                **config,
                **{k: shot[k] for k in ("emotion", "rate") if k in shot},
            }
            path = voices.speak(shot.get("spoken", shot["text"]), options)
        else:
            folder = ROOT / config["speech"]
            text = shot.get("spoken", shot["text"])
            path = (
                "generated/voice/"
                + key(text, config, stamp(folder / "model.onnx"))
                + ".wav"
            )
            from pathlib import Path

            if not Path(path).exists():
                speak(text, Path(path), folder, config["speed"], config["threads"])
        with wave.open(path) as f:
            yield path, f.getnframes() / f.getframerate()
