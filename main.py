# SPDX-License-Identifier: MIT
"""Write the bundled snowman picture to the make.fun output directory.

The artwork (``entry.png``, 1024x1024) ships beside this file. Running the
program copies it, byte for byte, to ``entry.png`` inside
``MAKEFUN_OUTPUT_DIR`` (or ``/output`` when the variable is unset), so every
run produces exactly the same picture.
"""

import os
import shutil
import struct
import sys
from pathlib import Path

MAX_BYTES = 1024 * 1024  # 1 MiB
EXPECTED_SIZE = (1024, 1024)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read (width, height) from a PNG IHDR chunk without any imaging lib."""
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("bundled asset is not a PNG file")
    if data[12:16] != b"IHDR":
        raise ValueError("bundled PNG has no IHDR chunk where expected")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    if not source.is_file():
        print(f"error: bundled picture not found: {source}", file=sys.stderr)
        return 1

    data = source.read_bytes()
    if not data:
        print("error: bundled picture is empty", file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print(f"error: picture is {len(data)} bytes, over the 1 MiB cap",
              file=sys.stderr)
        return 1
    try:
        dimensions = png_dimensions(data)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if dimensions != EXPECTED_SIZE:
        print(f"error: picture is {dimensions[0]}x{dimensions[1]}, "
              f"expected {EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}",
              file=sys.stderr)
        return 1

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    # Write via a sibling temp file, then rename, so a reader can never
    # observe a half-copied picture if the process is interrupted.
    staging = output_dir / ".entry.png.tmp"
    shutil.copyfile(source, staging)
    os.replace(staging, destination)

    written = destination.read_bytes()
    if written != data:
        print("error: written picture differs from the bundled asset",
              file=sys.stderr)
        return 1
    print(f"wrote {destination} ({len(written)} bytes, "
          f"{dimensions[0]}x{dimensions[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
