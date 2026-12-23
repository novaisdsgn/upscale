"""Measure the installed Windows CLI against a known RGB reference, with isolated profiles."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image, __version__ as pillow_version

REFERENCE = Path(__file__).resolve().parents[1] / "docs" / "original.png"


def psnr(image, reference):
    if image.size != reference.size:
        raise ValueError(f"Unexpected output dimensions: {image.size}")
    delta = np.asarray(image.convert("RGB"), dtype=float) - np.asarray(reference, dtype=float)
    mse = np.mean(delta ** 2)
    return round(float(10 * np.log10(255 ** 2 / mse)), 2) if mse else "infinite"


def measure(cli, scale, mode, reference, output):
    small = reference.resize(tuple(n // scale for n in reference.size), Image.Resampling.LANCZOS)
    bicubic = small.resize(reference.size, Image.Resampling.BICUBIC)
    times, scores = [], []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        local = root / "profile"
        local.mkdir()
        env = dict(os.environ, LOCALAPPDATA=str(local), TMP=temp, TEMP=temp)
        for trial in range(4):
            folder = root / str(trial)
            folder.mkdir()
            src = folder / "test.png"
            small.save(src)
            start = time.perf_counter()
            result = subprocess.run([cli, "upscale", "--mode", mode, "--scale", str(scale), src],
                                    cwd=folder, env=env, capture_output=True, timeout=300)
            elapsed = time.perf_counter() - start
            if result.returncode or not json.loads(result.stdout)["ok"]:
                raise RuntimeError((result.stdout + result.stderr).decode("utf8", "replace"))
            path, = (folder / "upscaled").glob("*.png")
            with Image.open(path) as image:
                score = psnr(image, reference)
            if trial:
                times.append(round(elapsed, 3))
                scores.append(score)
            if trial == 1 and output:
                (output / f"input-{scale}.png").write_bytes(src.read_bytes())
                (output / f"{mode}-{scale}.png").write_bytes(path.read_bytes())
    return dict(scale=scale, mode=mode, input_px=small.size, seconds=times,
                median_s=statistics.median(times), psnr_db=scores, bicubic_db=psnr(bicubic, reference))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("--export", type=Path, help="New directory for first measured samples")
    args = parser.parse_args()
    cli = args.cli.resolve(strict=True)
    if args.export:
        args.export.mkdir()
    reference = Image.open(REFERENCE).convert("RGB")
    rows = []
    for scale in (2, 3):
        for mode in ("fast", "normal"):
            rows.append(measure(cli, scale, mode, reference, args.export))
    print(json.dumps(dict(cli_sha256=hashlib.sha256(cli.read_bytes()).hexdigest(),
                          reference_sha256=hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
                          pillow=pillow_version, numpy=np.__version__, results=rows), indent=2))


if __name__ == "__main__":
    main()
