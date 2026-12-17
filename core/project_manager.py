import os, yaml
from pathlib import Path
from core.cache_manager import ROOT


def config(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8-sig"))


def open_project(name):
    if Path(name).name != name or name in (".", "..", ""):
        raise ValueError(name)
    p = ROOT / "projects" / name
    p.mkdir(exist_ok=True)
    os.chdir(p)
    for folder in "input/videos input/images input/audio input/references analysis/thumbnails planning generated/voice generated/subtitles generated/graphics generated/music workspace/clips workspace/composites workspace/cache preview output/videos output/subtitles output/editable_project reports".split():
        Path(folder).mkdir(exist_ok=True, parents=True)
    if not Path("brief.md").exists():
        Path("brief.md").write_text("", encoding="utf8")
    if not Path("project.yaml").exists():
        Path("project.yaml").write_text('title: ""', encoding="utf8")
    return config("project.yaml")
