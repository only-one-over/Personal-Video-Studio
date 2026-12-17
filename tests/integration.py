import sys, os, tempfile
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / ".deps")]
from core.cache_manager import read, save
from core.timeline import validate
from modules.rendering.renderer import render
from modules.planning.director import direct, review
from modules.review.quality import inspect


def test_sample():
    here = Path.cwd()
    demo = root / "projects/demo_project"
    tl = read(demo / "planning/timeline.json")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            for d in "workspace/cache generated/subtitles output/subtitles preview reports".split():
                Path(d).mkdir(parents=True)
            for c in tl["audio"] + tl["video"]:
                if not c.get("resource"):
                    c["asset"] = str(demo / c["asset"])
            tl["duration"] = 2
            tl["video"] = tl["video"][:1]
            base = tl["video"][0]
            base.update(source_out=base["source_in"] + 2.5, speed=1.25, transition=0.12)
            tl["video"].append(dict(base, track=1, box=[0.1, 0.1, 0.3]))
            tl["audio"] = tl["audio"][:1]
            tl["audio"][0].update(
                source_out=base["source_out"], speed=1.25, envelope=[[0, 0.6], [2, 1]]
            )
            tl["subtitles"] = [dict(start=0.1, end=1.9, text="测试")]
            save("planning/timeline.json", tl)
            target = render(tl, [360, 640, 24, 23], "preview")
            inspect(target, tl, "integration")
            first = target.stat().st_mtime_ns
            render(tl, [360, 640, 24, 23], "preview")
            assert first == target.stat().st_mtime_ns
            Path("brief.md").touch()
            save("analysis/assets.json", {"a": {"duration": 5}})
            save(
                "analysis/scenes.json",
                [dict(asset="a", brightness=50, sharpness=3, time=1, image="unused")],
            )
            responses = [
                dict(shots=[dict(asset="a", source_in=1, text="test")]),
                dict(fixes=[dict(index=0, text="updated")]),
            ]
            with patch("modules.planning.director.ask", side_effect=responses):
                direct({}, dict(max_images=1))
                assert review({}, dict(max_images=1))
                assert read("planning/storyboard.json")[0]["text"] == "updated"
            tl["video"][0]["speed"] = 0
            try:
                validate(tl)
            except ValueError:
                pass
            else:
                raise AssertionError("zero speed accepted")
        finally:
            os.chdir(here)


if __name__ == "__main__":
    test_sample()
