"""Run before and after the JavaScript test, using the same output directory."""
import sys
from pathlib import Path
from test_conversion import BANK, SINGLE, check_web

folder = Path(sys.argv[1])
if sys.argv[2:] == ["--check"]:
    check_web(folder)
    print("32 matching FXPs")
else:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bank.syx").write_bytes(BANK)
    (folder / "single.syx").write_bytes(SINGLE)
    (folder / "bad.syx").write_bytes(SINGLE[:-2] + bytes([SINGLE[-2] ^ 1, 247]))
    (folder / "truncated.syx").write_bytes(SINGLE[:-1])
