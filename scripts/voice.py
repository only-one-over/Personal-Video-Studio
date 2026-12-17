"""One-shot audition, using the same project and license policy as the pipeline."""

import sys, argparse
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / ".deps")]
from core.project_manager import open_project, config
from adapters.qwen import SPEAKERS
from modules.speech.voices import speak, select
from modules.speech.audition import choose


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("text")
    cli.add_argument("--project", required=True)
    cli.add_argument("--engine", choices=["qwen", "breeze", "auto"])
    cli.add_argument("--speaker", choices=SPEAKERS)
    cli.add_argument("--design")
    cli.add_argument("--preset")
    cli.add_argument("--reference")
    cli.add_argument("--emotion")
    cli.add_argument("--rate", type=float)
    cli.add_argument("--seed", type=int)
    args = vars(cli.parse_args())
    text = args.pop("text")
    project = open_project(args.pop("project"))
    if args["preset"] and (not args["reference"] or args["design"]):
        cli.error("A custom reference WAV requires its exact transcript and no design")
    cfg = {
        **config(root / "configs/models.yaml"),
        **project.get("speech", {}),
        **{k: v for k, v in args.items() if v is not None},
        "usage": project.get("usage", "commercial"),
    }
    if args["speaker"]:
        if (
            args["design"]
            or args["preset"]
            or args["reference"]
            or args["engine"] not in (None, "qwen")
        ):
            cli.error("--speaker selects Qwen CustomVoice exclusively")
        cfg["engine"] = "qwen"
        cfg.pop("design", None)
    elif args["preset"] or args["design"] or args["engine"] in ("auto", "breeze"):
        cfg.pop("speaker", None)
    if args["preset"]:
        cfg.pop("design", None)
    cfg["engine"] = choose([dict(text=text)], cfg)
    if select(cfg) == "melo":
        cli.error("Select qwen, breeze or auto")
    print(Path(speak(text, cfg)).resolve())


if __name__ == "__main__":
    main()
