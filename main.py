import sys, argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / ".deps"))
from core.orchestrator import execute

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "stage", choices="init analyze direct plan preview review final draft align all".split()
    )
    p.add_argument("--project", default="demo_project")
    p.add_argument("--ai", action="store_true")
    execute(**vars(p.parse_args()))
