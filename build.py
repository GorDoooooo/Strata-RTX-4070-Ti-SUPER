"""Build the pinned Strata source from an x64 Native Tools prompt."""
import argparse
import os
from pathlib import Path
import subprocess as sp
import shutil

PIN = "3f72fa282604d2405e00a73c928c5076bc0c0df0"
PATCH = "parser-8371.patch"
URL = "https://github.com/Niko1221/Strata.git"


def run(*args):
    sp.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    os.chdir(Path(__file__).absolute().parent)
    if not Path("Strata").exists():
        run("git", "-c", "core.autocrlf=false", "clone", "--branch", "v0.2.29",
            "--depth", "1", URL, "Strata")
    git = ["git", "-C", "Strata"]
    head = sp.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if head != PIN:
        raise SystemExit("Unexpected Strata revision. Use a fresh directory.")
    apply = [*git, "apply"]
    patch = "../" + PATCH
    if sp.run([*apply, "--reverse", "--check", patch], stderr=sp.DEVNULL).returncode:
        run(*apply, "--check", patch)
        run(*apply, patch)
    if args.source_only:
        return
    for tool in ("cl", "cmake", "ninja", "nvcc"):
        if not shutil.which(tool):
            raise SystemExit(f"Missing {tool}. Use an x64 VS developer prompt with CUDA on PATH.")
    if args.jobs < 1:
        raise SystemExit("Use at least one job.")
    for src, dest, target, flags in [
        ("engine", "pr-turbo", "strata", ["-DSTRATA_ENABLE_CUDA=ON",
         "-DCMAKE_CUDA_ARCHITECTURES=89-real", "-DSTRATA_GEOMETRY=q4_lite",
         "-DSTRATA_BUILD_TESTS=OFF", "-DSTRATA_BUILD_SPLIT=OFF",
         "-DSTRATA_NATIVE_EXPERTS=ON", "-DSTRATA_PORTABLE=OFF",
         "-DCMAKE_CUDA_COMPILER=" + shutil.which("nvcc").replace(chr(92), "/")]),
        ("terminal/tools/vision", "vision", "strata-vision", ["-DSTRATA_VISION_CUDA=OFF"]),
    ]:
        run("cmake", "-S", "Strata/" + src, "-B", "build/" + dest, "-G", "Ninja",
            "-DCMAKE_BUILD_TYPE=Release", *flags)
        run("cmake", "--build", "build/" + dest, "--target", target, "-j", str(args.jobs))
    out = Path("build/official-qwen4")
    out.mkdir(exist_ok=True)
    shutil.copy2("build/vision/bin/strata-vision.exe", out / "strata-vision.exe")


if __name__ == "__main__":
    main()
