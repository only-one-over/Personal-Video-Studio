from core.cache_manager import ROOT

MODEL = ROOT / "models/speech/breeze/breeze-tts-2-q8_0.gguf"


def command(text, target, cfg, preset=None):
    exe = next((ROOT / "tools/breeze").rglob("breeze-cli.exe"), None)
    if not exe:
        raise FileNotFoundError("Breeze executable not installed")
    direction = cfg.get("emotion") or "自然轻松，语速适中。"
    if not preset:
        direction = cfg["design"] + "。" + direction
    cmd = [
        exe,
        MODEL,
        "--text",
        text,
        "--instruction",
        direction,
        "--seed",
        str(cfg["seed"]),
        "--output",
        target,
        "--te-cpu",
        "--max-new",
        str(max(90, len(text) * 9)),
    ]
    if preset:
        cmd += ["--ref-audio", preset, "--ref-text", cfg["reference"]]
    return cmd
