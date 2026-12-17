import re, wave
from difflib import SequenceMatcher
import numpy as np
from modules.speech.voices import speak, select, exclusive
from modules.subtitles.alignment import analyze
from core.cache_manager import save


def score(path, text):
    with exclusive():
        transcript = analyze(path, "asr")
    clean = lambda s: re.sub(r"[^\w]", "", s.lower())
    accuracy = SequenceMatcher(None, clean(text), clean(transcript)).ratio()
    with wave.open(path) as w:
        seconds = w.getnframes() / w.getframerate()
        x = (
            np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
            / 32768
        )
    clipped = float(np.mean(abs(x) > 0.998))
    pace = len(clean(text)) / seconds
    penalty = min(0.25, max(0, pace - 7, 2 - pace) * 0.06) + min(0.25, clipped * 24)
    return dict(
        file=path,
        transcript=transcript,
        similarity=accuracy,
        seconds=seconds,
        clipped=clipped,
        score=round(accuracy - penalty, 4),
    )


def choose(board, cfg):
    if (
        cfg.get("engine") != "auto"
        or cfg.get("usage") not in ("research", "noncommercial")
        or cfg.get("preferred")
    ):
        return select(cfg)
    candidates = [s for s in board if not s.get("recording")][:2]
    if not candidates:
        return "qwen"
    results = {}
    for engine in ["qwen", "breeze"]:
        trials = []
        for shot in candidates:
            text = shot.get("spoken", shot["text"])
            path = speak(
                text,
                dict(
                    cfg,
                    engine=engine,
                    **{k: shot[k] for k in ("emotion", "rate") if k in shot},
                ),
            )
            trials.append(score(path, text))
        results[engine] = trials
    best = max(results, key=lambda k: sum(x["score"] for x in results[k]))
    save(
        "reports/audition.json",
        dict(
            selected=best,
            trials=results,
            usage="noncommercial",
            criteria="ASR similarity minus clipping and extreme pace penalties. Ties favor Qwen.",
        ),
    )
    return best
