"""Run from workstation root after the verified domestic download."""

from pathlib import Path
import subprocess, hashlib, json, sys, shutil

root = Path("models/speech/breeze")
root.mkdir(parents=True, exist_ok=True)
src = Path("cache/modelscope/Breeze-TTS-2")
target = root / "breeze-tts-2-q8_0.gguf"
tmp = Path("cache/tmp/breeze-f16.gguf")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


records = {
    x["path"]: x
    for x in map(
        json.loads, Path("logs/downloads/verified.jsonl").read_text().splitlines()
    )
}
for p in [
    src / "model-00001-of-00002.safetensors",
    src / "model-00002-of-00002.safetensors",
    src / "audio_tokenizer/model.safetensors",
    src / "tokenizer.json",
    src / "config.json",
    src / "model.safetensors.index.json",
    src / "audio_tokenizer/config.json",
]:
    if digest(p) != records[str(p)]["sha256"]:
        raise ValueError(p)
if not target.exists():
    if not tmp.exists():
        part = tmp.with_suffix(".building.gguf")
        subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "third_party/Breeze-TTS-2.cpp/scripts/convert_hf_to_gguf.py",
                src,
                "-o",
                part,
                "--dtype",
                "f16",
            ],
            check=True,
        )
        part.replace(tmp)
    import time

    for _ in range(600):
        if list(Path("tools/breeze").rglob("breeze-quantize.exe")):
            break
        time.sleep(3)
    exe = next(Path("tools/breeze").rglob("breeze-quantize.exe"))
    partial = target.with_suffix(".local.tmp")
    subprocess.run([exe, tmp, partial, "q8_0"], check=True)
    import gguf

    reader = gguf.GGUFReader(str(partial))
    if not any(t.tensor_type.name == "Q8_0" for t in reader.tensors):
        raise ValueError("No Q8 tensors")
    if any(
        t.name.startswith("dd.") and t.tensor_type.name not in ("Q8_0", "F16", "F32")
        for t in reader.tensors
    ):
        raise ValueError("Unexpected low precision depth decoder")
    del reader
    partial.replace(target)
shutil.copyfile(src / "LICENSE", root / "LICENSE")
(root / "NOTICE").write_text(
    "Breeze TTS 2 is licensed under the BreezeBlue Research and Non-Commercial License Agreement. Copyright (c) 2026 RESONIA, INC. All Rights Reserved.\nDerived from Breeze TTS 2 by BreezeBlue and licensed for research and non-commercial use only.\nConverted locally from safetensors to F16, then Q8_0 without --depth.\n",
    encoding="utf8",
)
sha = digest(target)
record = dict(
    model=str(target),
    sha256=sha,
    bytes=target.stat().st_size,
    source="https://modelscope.cn/models/BreezeBlue/Breeze-TTS-2",
    framework=subprocess.check_output(
        ["git", "-C", "third_party/Breeze-TTS-2.cpp", "rev-parse", "HEAD"], text=True
    ).strip(),
    license="research/non-commercial only",
    matches_upstream=sha
    == "a02bcc4b69b0601032727f8040c4942149b1b73aa0f69022fe5aaa6a8f0ef879",
)
Path("manifests/breeze.json").write_text(json.dumps(record, indent=2))
print(record)
