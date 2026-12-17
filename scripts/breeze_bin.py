from fetch import client, Path, time, zipfile, hashlib, json
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

name = "breeze-tts-2-v0.1.7-windows-x64-vulkan.zip"
url = "https://github.com/HoppouAI/Breeze-TTS-2.cpp/releases/download/v0.1.7/" + name
dst = Path("downloads/installers") / name
part = dst.with_suffix(".zip.part")
size = 72930161
if not dst.exists():
    start = part.stat().st_size if part.exists() else 0
    block = 2097152
    signed = client.get(url, allow_redirects=False, stream=True, timeout=25).headers[
        "location"
    ]
    assert urlparse(signed).hostname == "release-assets.githubusercontent.com"

    def fetch(i):
        end = min(i + block, size)
        p = Path("cache/tmp") / f"breeze-{i}"
        for n in range(6):
            offset = i + (p.stat().st_size if p.exists() else 0)
            if offset == end:
                return p
            try:
                with client.get(
                    signed,
                    headers={"Range": f"bytes={offset}-{end - 1}"},
                    stream=True,
                    timeout=30,
                ) as r:
                    if r.status_code != 206 or not r.headers[
                        "Content-Range"
                    ].startswith(f"bytes {offset}-"):
                        raise ValueError(r.status_code)
                    with p.open("ab") as f:
                        for b in r.iter_content(65536):
                            f.write(b)
                    if p.stat().st_size == end - i:
                        return p
            except Exception as e:
                print(i, type(e).__name__, flush=True)
                time.sleep(2)
        raise RuntimeError(i)

    with ThreadPoolExecutor(8) as pool:
        pieces = list(pool.map(fetch, range(start, size, block)))
    with part.open("ab") as f:
        for p in pieces:
            f.write(p.read_bytes())
    assert part.stat().st_size == size
    sha = hashlib.sha256(part.read_bytes()).hexdigest()
    asset = next(
        a
        for a in client.get(
            "https://api.github.com/repos/HoppouAI/Breeze-TTS-2.cpp/releases/tags/v0.1.7"
        ).json()["assets"]
        if a["name"] == name
    )
    if "sha256:" + sha != asset["digest"]:
        raise ValueError("SHA mismatch")
    part.replace(dst)
    with open("logs/downloads/verified.jsonl", "a") as f:
        f.write(
            json.dumps(
                dict(url=url, path=str(dst), size=size, sha256=sha, time=time.time())
            )
            + "\n"
        )
with zipfile.ZipFile(dst) as z:
    z.extractall("tools/breeze")
