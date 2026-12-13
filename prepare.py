"""Verify weights, create a Strata pack and reproduce the 4070 Ti SUPER expert ranking."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

TOOLS = Path("Strata/terminal/tools")
OUT = Path("models/strata-iq4xs")
GGUF = Path("models/Qwen4-35B-A3B-GGUF")
DRAFT = Path("models/Qwen4-35B-A3B-Dflash2")
PART = "Qwen4-35B-A3B-UD-IQ4_XS-0000{}-of-00002.gguf"
FIRST, SECOND = (GGUF / "UD-IQ4_XS" / PART.format(i) for i in (1, 2))
SOURCES = {
    FIRST: "513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c",
    SECOND: "419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4",
    GGUF / "mmproj-BF16.gguf": "db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e",
    DRAFT / "config.json": "62812584d0cb5a1824a8141d7996cd546a97df952fe785a8e6e0c07e96a0801f",
    DRAFT / "model.safetensors": "50dd263ecee4e8e8ec26c1a7c3d3b9630450305483c35cad2f4b60cb7ad3dc9d",
}


def verify(path, expected):
    if not path.is_file():
        raise SystemExit(f"Missing {path}. See README for downloads.")
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch for {path}: {actual}")
    print("Verified", path, flush=True)


def profile():
    order = list(map(int, Path("expert-order.txt").read_text(encoding="ascii").split()))
    if sorted(order) != list(range(10240)):
        raise ValueError("Invalid expert order")
    slots = [0] * len(order)
    data = bytearray(struct.pack("<4s5I", b"STRP", 1, 40, 256, len(order), len(order)))
    for rank, index in enumerate(order):
        slots[index] = rank
        data.extend(struct.pack("<HH", *divmod(index, 256)))
    data.extend(struct.pack("<10240i", *slots))
    if hashlib.sha256(data).hexdigest() != "61a4bd3e90ee35802c6e4d4cdc5485e32cda04e52cdb3f7f5a34d90f84d58591":
        raise ValueError("Unexpected profile hash")
    return data


def tool(name, *args):
    subprocess.run([sys.executable, "-u", TOOLS / name, *args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    os.chdir(Path(__file__).absolute().parent)
    data = profile()
    config = json.loads(Path("strata-qwen4.json").read_text(encoding="utf8"))
    for path, expected in SOURCES.items():
        verify(path, expected)
    if args.check_only:
        return
    if not (TOOLS / "iq_pack.py").is_file():
        raise SystemExit("Run python build.py first.")
    if OUT.exists() and any(OUT.iterdir()):
        raise SystemExit(f"{OUT} is not empty. Move it aside before preparing a new pack.")
    OUT.mkdir(parents=True, exist_ok=True)
    trunk = OUT / "trunk40.gguf"
    tool("qwen4_split_gguf.py", "--gguf", FIRST, "--out", trunk)
    tool("iq_pack.py", "--gguf", trunk, "--out", OUT / "pack", "--compat-bf16")
    tool("dflash2_pack.py", DRAFT / "model.safetensors", DRAFT / "config.json",
         config["dflash2"]["pack"], "--q4_0", "--q4_0-selector")
    (OUT / "expert-profile.bin").write_bytes(data)
    print("Ready. Run Start-Qwen4.cmd")


if __name__ == "__main__":
    main()
