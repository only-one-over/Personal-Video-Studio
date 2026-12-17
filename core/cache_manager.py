import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def key(*items):
    return hashlib.sha256(
        json.dumps(items, sort_keys=True, default=str).encode()
    ).hexdigest()[:24]


def stamp(path):
    p = Path(path)
    return [str(p), p.stat().st_size, p.stat().st_mtime_ns]


def save(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    temp.replace(p)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))
