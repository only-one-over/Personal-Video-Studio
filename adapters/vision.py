import base64, json, os, subprocess
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from core.cache_manager import key, save, read, stamp


def select(cfg):
    url = os.getenv("STUDIO_URL", cfg["vision_url"])
    model = os.getenv("STUDIO_MODEL", cfg["vision_model"])
    if url=='local':return url,model
    if not model:
        if url != "http://127.0.0.1:11434/v1/chat/completions":
            raise ValueError("Set STUDIO_MODEL")
        try:
            free = int(
                subprocess.check_output(
                    [
                        "nvidia-smi",
                        "--query-gpu=memory.free",
                        "--format=csv,noheader,nounits",
                    ]
                ).splitlines()[0]
            )
        except (OSError, subprocess.SubprocessError, ValueError):
            free = 0
        models = json.load(urlopen("http://127.0.0.1:11434/api/tags", timeout=4))[
            "models"
        ]
        choices = [
            m
            for m in models
            if m["name"].startswith(("qwen3-vl", "qwen2.5vl", "llava"))
        ]
        if not choices:
            raise ValueError("Configure a vision model in configs/models.yaml")
        suitable = [m for m in choices if m["size"] < free * 800000]
        model = (
            max(suitable, key=lambda m: m["size"])
            if suitable
            else min(choices, key=lambda m: m["size"])
        )["name"]
    if urlparse(url).hostname not in (
        "localhost",
        "127.0.0.1",
        "::1",
    ) and not url.startswith("https://"):
        raise ValueError("Remote inference requires HTTPS")
    return url, model


def ask(cfg, prompt, frames):
    url, model = select(cfg)
    cache = Path("workspace/cache") / (
        key(url, model, prompt, [stamp(f) for f in frames]) + ".json"
    )
    if cache.exists():
        return read(cache)
    parts = [dict(type="text", text=prompt)]
    for f in frames:
        data = base64.b64encode(Path(f).read_bytes()).decode()
        parts.append(
            dict(type="image_url", image_url=dict(url="data:image/jpeg;base64," + data))
        )
    payload = dict(
        model=model,
        messages=[dict(role="user", content=parts)],
        response_format=dict(type="json_object"),
    )
    headers = {"Content-Type": "application/json"}
    token = os.getenv("STUDIO_KEY")
    if token:
        headers["Authorization"] = "Bearer " + token
    if url=='local':
        from adapters.local_vision import server
        payload.update(temperature=.25,max_tokens=1500,seed=36)
        if 'fixes' in prompt:
            schema=dict(type='object',properties=dict(notes=dict(type='string'),fixes=dict(type='array',maxItems=3,items=dict(type='object',properties=dict(index=dict(type='integer'),text=dict(type='string',minLength=1,maxLength=30)),required=['index','text']))),required=['notes','fixes'])
            payload['response_format']=dict(type='json_schema',json_schema=dict(name='review',schema=schema,strict=True))
        with server() as (http,endpoint):
            with http.open(Request(endpoint,json.dumps(payload).encode(),{'Content-Type':'application/json'}),timeout=240) as r:
                raw=json.load(r)['choices'][0]['message']['content']
                save('reports/last-model.json',raw)
                result=json.loads(raw[raw.index('{'):raw.rindex('}')+1])
        save(cache,result)
        return result
    with urlopen(
        Request(url, json.dumps(payload).encode(), headers), timeout=240
    ) as response:
        result = json.loads(json.load(response)["choices"][0]["message"]["content"])
    save(cache, result)
    return result
