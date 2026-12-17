from fetch import get, client, Path
from concurrent.futures import ThreadPoolExecutor

repo = "BreezeBlue/Breeze-TTS-2"
files = client.get(
    f"https://modelscope.cn/api/v1/models/{repo}/repo/files?Recursive=true", timeout=30
).json()["Data"]["Files"]


def fetch(x):
    p = x["Path"]
    if p in (
        "config.json",
        "LICENSE",
        "tokenizer.json",
        "model.safetensors.index.json",
        "audio_tokenizer/config.json",
    ) or p.endswith(".safetensors"):
        get(
            f"https://modelscope.cn/models/{repo}/resolve/master/{p}",
            Path("cache/modelscope/Breeze-TTS-2") / p,
            x["Size"],
            x["Sha256"],
        )


with ThreadPoolExecutor(3) as pool:
    list(pool.map(fetch, files))
