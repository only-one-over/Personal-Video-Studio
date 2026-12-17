"""Create a five-speaker comparison from the same Mandarin line."""

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / ".deps")]
from adapters.ffmpeg.tools import run
from core.project_manager import open_project, config
from core.cache_manager import save
from modules.speech.voices import speak
from modules.speech.audition import score


def main():
    open_project("customvoice_demo")
    settings = config(root / "configs/models.yaml")
    text = "我本来就想试试角色能不能跑，结果一回头，整个军营都在追我！"
    samples = {}
    args = []
    filters = []
    for i, speaker in enumerate(("Dylan", "Eric", "Uncle_Fu", "Vivian", "Serena")):
        options = dict(
            settings,
            engine="qwen",
            speaker=speaker,
            emotion="像跟朋友吐槽，前半句随意，后半句惊讶，带点笑意。",
        )
        clip = speak(text, options)
        samples[speaker] = score(clip, text)
        print(speaker, samples[speaker], flush=True)
        args.extend(["-i", clip])
        filters.append(
            f"[{i}:a]loudnorm=I=-17:TP=-2:LRA=9,aresample=24000,apad=pad_dur=0.75[a{i}]"
        )
    filters.append(
        "".join(f"[a{i}]" for i in range(len(samples))) + "concat=n=5:v=0:a=1[all]"
    )
    run(
        *args,
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[all]",
        "preview/CustomVoice.wav",
    )
    save("reports/speakers.json", samples)


if __name__ == "__main__":
    main()
