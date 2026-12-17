from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / ".deps")]
from modules.speech.voices import select, guard

for usage in [None, "commercial", "unknown"]:
    assert select(dict(engine="auto", preferred="breeze", usage=usage)) == "qwen"
    try:
        select(dict(engine="breeze", usage=usage))
    except PermissionError:
        pass
    else:
        raise AssertionError("unsafe engine selection")
    try:
        guard(dict(audio=[dict(asset="generated/voice/breeze-nc/sample.wav")]), usage)
    except PermissionError:
        pass
    else:
        raise AssertionError("unsafe timeline")
assert select(dict(engine="breeze", usage="research")) == "breeze"
print("Speech policy OK")
