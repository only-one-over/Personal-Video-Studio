from functools import lru_cache
import wave
import numpy as np
import sherpa_onnx as s


@lru_cache(1)
def engine(folder, threads):
    v = s.OfflineTtsVitsModelConfig(
        model=str(folder / "model.onnx"),
        tokens=str(folder / "tokens.txt"),
        lexicon=str(folder / "lexicon.txt"),
        dict_dir=str(folder / "dict"),
    )
    config = s.OfflineTtsConfig(
        model=s.OfflineTtsModelConfig(vits=v, num_threads=threads)
    )
    return s.OfflineTts(config)


def speak(text, path, folder, speed, threads):
    audio = engine(folder, threads).generate(text, speed=speed)
    x = np.asarray(audio.samples)
    active = np.flatnonzero(abs(x) > 0.005)
    if not len(active):
        raise ValueError("Silent speech: " + text)
    x = x[max(0, active[0] - 1000) : active[-1] + 2200]
    temp = path.with_suffix(".part")
    with wave.open(str(temp), "wb") as f:
        f.setparams((1, 2, audio.sample_rate, 0, "NONE", "NONE"))
        f.writeframes((x / max(0.001, abs(x).max()) * 29500).astype("<i2").tobytes())
    temp.replace(path)
