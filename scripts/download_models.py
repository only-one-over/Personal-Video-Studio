import hashlib, tarfile
from urllib.request import urlretrieve
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / "models/speech"
folder.mkdir(parents=True, exist_ok=True)
name = "vits-melo-tts-zh_en"
archive = folder / "voice.tar.bz2"
if not (folder / name / "model.onnx").exists():
    if not archive.exists():
        temp = archive.with_suffix(".part")
        urlretrieve(
            f"https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/{name}.tar.bz2",
            temp,
        )
        temp.replace(archive)
    with archive.open("rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != "e58351ed7149f290a54534538badd4077cdbe6fddc964b24d0bee870415d1514"
        ):
            raise ValueError("Archive differs from tested model")
    with tarfile.open(archive) as f:
        f.extractall(folder, filter="data")
