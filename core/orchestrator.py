from core.project_manager import open_project, config, ROOT, Path
from core.cache_manager import read, save
from core.timeline import build
from modules.perception.asset_indexer import analyze
from modules.rendering.renderer import render


def execute(stage, project, ai=False):
    settings = open_project(project)

    def cfg(name):
        return config(ROOT / f"configs/{name}.yaml")

    def step(name):
        return stage in ("all", name)

    if stage in ("preview", "final", "draft", "review", "align"):
        from modules.speech.voices import guard

        guard(read("planning/timeline.json"), settings.get("usage", "commercial"))
    if stage == "init":
        return
    if step("analyze"):
        analyze(cfg("pipeline")["sample_interval"])
    if stage == "direct" or (ai and stage == "all"):
        from modules.planning.director import direct

        direct(cfg("models"), cfg("pipeline"))
    if step("plan"):
        board = read("planning/storyboard.json")
        build(
            board,
            read("analysis/assets.json"),
            settings,
            {**cfg("models"), **settings.get("speech", {})},
            cfg("audio"),
            cfg("styles"),
        )
        Path("planning/script.md").write_text(
            "\n\n".join(c["text"] for c in board), encoding="utf8"
        )
    if stage == "align" or (step("plan") and settings.get("align", True)):
        from modules.subtitles.alignment import align

        align(read("planning/timeline.json"))
    if stage == "draft":
        from modules.rendering.exporter import export_draft

        export_draft()
    if stage == "review":
        from modules.planning.director import review

        if review(cfg("models"), cfg("pipeline")):
            execute("plan", project)
            execute("preview", project)
    for mode in ("preview", "final"):
        if step(mode):
            tl = read("planning/timeline.json")
            out = render(tl, cfg("rendering")[mode], mode)
            if tl.get("speech_engine") == "breeze":
                save(
                    out.with_suffix(".breeze-nc.json"),
                    dict(
                        engine="breeze",
                        usage="research/noncommercial",
                        license="https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE",
                    ),
                )
            from modules.review.quality import inspect

            inspect(out, tl, mode)
            if ai and mode == "preview" and stage == "all":
                execute("review", project)
            if mode == "final":
                save("output/editable_project/timeline.json", tl)
