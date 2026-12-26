# Eight Arms, Every Station Covered — make.fun entry.
#
# Writes one square illustration: a focused coral octopus chef in a white
# knotted headband running a busy ramen kitchen, all eight arms on
# different jobs at once — ladling the big pot, lifting noodles with
# chopsticks, pouring broth from a kettle, chopping scallions, placing a
# halved egg, shaking seasoning, serving a steaming bowl across the
# counter, and ringing the brass service bell. Warm lantern light, steam
# everywhere, no text anywhere in the image.
#
# The artwork is this entry's own picture, shipped beside this file as
# ramen.png (1024x1024 PNG, palette-quantised to sit well under the
# 1 MiB gate). Before writing, the program checks the bounty gate itself
# with the standard library only, so the check holds offline and without
# PIL: the file must match the recorded sha256, every PNG chunk must
# carry a valid CRC and the stream must end exactly at IEND, and the
# IHDR must be square and within 1024x1024. The bytes are written
# directly to the destination, chmodded 0644, then read back and
# re-hashed, so a torn or swapped copy can never pass silently.
#
# Run it:  MAKEFUN_OUTPUT_DIR=out python3 main.py   (writes out/entry.png)
#          OUTPUT_DIR=out python3 main.py           (same, fallback name)
# With neither set, it writes /output/entry.png.

import binascii
import hashlib
import os
import struct
import sys
from pathlib import Path

IMAGE_FILE = Path(__file__).resolve().parent / "ramen.png"
IMAGE_SHA256 = "802f375d156e4918c049d42c6eb0e1860d2edf2569b023fc8c4d61e5e235dd24"

MAX_BYTES = 1_048_576  # 1 MiB gate
MAX_SIDE = 1024        # 1024x1024 gate
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def parse_png(raw: bytes) -> tuple[int, int]:
    """Validate the whole PNG chunk stream; return (width, height).

    Walks every chunk after the 8-byte signature, checking each chunk's
    length stays inside the file and its CRC-32 matches, requires IHDR
    first and IEND last with nothing trailing, and reads the dimensions
    from IHDR. Anything else is not a whole PNG this entry can ship.
    """
    if raw[:8] != PNG_SIGNATURE:
        raise ValueError("missing PNG signature")
    pos = 8
    width = height = None
    seen_iend = False
    while pos < len(raw):
        if pos + 8 > len(raw):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", raw[pos:pos + 4])
        chunk_type = raw[pos + 4:pos + 8]
        data_start = pos + 8
        data_end = data_start + length
        if data_end + 4 > len(raw):
            raise ValueError(f"chunk {chunk_type!r} overruns the file")
        (stored_crc,) = struct.unpack(">I", raw[data_end:data_end + 4])
        actual_crc = binascii.crc32(chunk_type + raw[data_start:data_end])
        if actual_crc & 0xFFFFFFFF != stored_crc:
            raise ValueError(f"chunk {chunk_type!r} fails its CRC check")
        if width is None and chunk_type != b"IHDR":
            raise ValueError("first chunk is not IHDR")
        if chunk_type == b"IHDR":
            if length != 13:
                raise ValueError("IHDR chunk is not 13 bytes")
            width, height = struct.unpack(
                ">II", raw[data_start:data_start + 8])
            if width == 0 or height == 0:
                raise ValueError(f"implausible dimensions {width}x{height}")
        if chunk_type == b"IEND":
            seen_iend = True
            pos = data_end + 4
            break
        pos = data_end + 4
    if not seen_iend:
        raise ValueError("missing IEND chunk (truncated PNG?)")
    if pos != len(raw):
        raise ValueError("trailing bytes after IEND")
    return width, height


def check_gate(raw: bytes) -> tuple[int, int]:
    """Refuse to write anything that would fail the bounty gate."""
    if len(raw) > MAX_BYTES:
        raise SystemExit(f"ramen.png is {len(raw)} bytes, over the 1 MiB gate")
    digest = hashlib.sha256(raw).hexdigest()
    if digest != IMAGE_SHA256:
        raise SystemExit(f"ramen.png sha256 {digest} != recorded {IMAGE_SHA256}")
    try:
        width, height = parse_png(raw)
    except ValueError as exc:
        raise SystemExit(f"ramen.png is not a whole PNG: {exc}") from exc
    if width != height:
        raise SystemExit(f"image is {width}x{height}, not square")
    if width > MAX_SIDE:
        raise SystemExit(f"image is {width}x{height}, over the 1024x1024 gate")
    return width, height


def resolve_output_path() -> Path:
    """MAKEFUN_OUTPUT_DIR wins, then OUTPUT_DIR, then /output."""
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
               or os.environ.get("OUTPUT_DIR", "").strip()
               or "/output")
    return Path(out_dir) / "entry.png"


def write_image_entry(raw: bytes) -> Path:
    """Write the entry image directly, then prove the disk bytes match."""
    out_path = resolve_output_path()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(out_path, "wb") as fh:
            fh.write(raw)
        os.chmod(out_path, 0o644)
    except OSError as exc:
        raise SystemExit(f"could not write {out_path}: {exc}") from exc
    if hashlib.sha256(out_path.read_bytes()).hexdigest() != IMAGE_SHA256:
        raise SystemExit(f"{out_path} on disk does not match ramen.png")
    return out_path


def main() -> int:
    try:
        raw = IMAGE_FILE.read_bytes()
    except OSError as exc:
        print(f"error: cannot read shipped artwork {IMAGE_FILE}: {exc}",
              file=sys.stderr)
        return 1
    width, height = check_gate(raw)
    entry_path = write_image_entry(raw)
    print(f"wrote {entry_path} ({len(raw)} bytes, {width}x{height} PNG, "
          f"sha256 {IMAGE_SHA256})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
