"""Read-only inspector for Easy Multi Save EMSH files.

It unwraps the EMS header and Unreal's chunked compressed stream. It never
writes back to the game save; optional output is written only to a
caller-supplied path for inspection.
"""

from __future__ import annotations

import argparse
import subprocess
import struct
import tempfile
import zlib
from pathlib import Path


UE_COMPRESSED_TAG = b"\xc1\x83\x2a\x9e"
DEFAULT_OOZ = Path(__file__).with_name("ooz-7.0") / "64bit" / "ooz.exe"


def decompress_oodle(payload: bytes, expected_size: int, ooz: Path) -> bytes:
    """Decode one trusted Oodle block with the open-source ooz utility."""
    if not ooz.is_file():
        raise ValueError(f"Oodle decoder not found: {ooz}")
    with tempfile.TemporaryDirectory(prefix="ems_oodle_") as temp_dir:
        source = Path(temp_dir) / "chunk.ooz"
        target = Path(temp_dir) / "chunk.raw"
        source.write_bytes(struct.pack("<Q", expected_size) + payload)
        result = subprocess.run(
            [str(ooz), "-f", str(source), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0 or not target.is_file():
            detail = (result.stderr or result.stdout).strip()
            raise ValueError(f"Oodle decode failed: {detail}")
        return target.read_bytes()


def decompress_proxy_chunks(
    blob: bytes, ooz: Path = DEFAULT_OOZ
) -> tuple[bytes, list[dict[str, int]]]:
    """Decompress consecutive UE5 FArchive compressed-proxy chunks."""
    cursor = blob.find(UE_COMPRESSED_TAG)
    if cursor < 0:
        raise ValueError("Unreal compressed-proxy tag not found")

    output = bytearray()
    chunks: list[dict[str, int]] = []

    while cursor < len(blob) and blob[cursor : cursor + 4] == UE_COMPRESSED_TAG:
        start = cursor
        if cursor + 49 > len(blob):
            raise ValueError(f"Truncated chunk header at 0x{cursor:x}")

        marker = struct.unpack_from("<I", blob, cursor + 4)[0]
        max_chunk = struct.unpack_from("<Q", blob, cursor + 8)[0]
        algorithm = blob[cursor + 16]
        compressed_size, uncompressed_size = struct.unpack_from(
            "<QQ", blob, cursor + 17
        )
        repeated_compressed, repeated_uncompressed = struct.unpack_from(
            "<QQ", blob, cursor + 33
        )

        if marker != 0x22222222:
            raise ValueError(f"Unexpected UE5 marker 0x{marker:08x} at 0x{cursor:x}")
        if (compressed_size, uncompressed_size) != (
            repeated_compressed,
            repeated_uncompressed,
        ):
            raise ValueError(f"Mismatched chunk sizes at 0x{cursor:x}")

        payload_start = cursor + 49
        payload_end = payload_start + compressed_size
        payload = blob[payload_start:payload_end]
        if len(payload) != compressed_size:
            raise ValueError(f"Truncated compressed data at 0x{cursor:x}")

        if algorithm == 2:
            raw = decompress_oodle(payload, uncompressed_size, ooz)
        elif algorithm == 3:
            try:
                raw = zlib.decompress(payload)
            except zlib.error as exc:
                raise ValueError(
                    f"Zlib decode failed for chunk at 0x{cursor:x}: {exc}"
                ) from exc
        else:
            raise ValueError(
                f"Chunk at 0x{cursor:x} uses unsupported algorithm {algorithm}"
            )
        if len(raw) != uncompressed_size:
            raise ValueError(
                f"Chunk at 0x{cursor:x}: expected {uncompressed_size} bytes, got {len(raw)}"
            )

        output.extend(raw)
        chunks.append(
            {
                "offset": start,
                "algorithm": algorithm,
                "max_chunk": max_chunk,
                "compressed": compressed_size,
                "uncompressed": uncompressed_size,
            }
        )
        cursor = payload_end

    return bytes(output), chunks


def printable_strings(data: bytes, minimum: int = 4) -> list[str]:
    strings: list[str] = []
    run = bytearray()
    for byte in data:
        if 32 <= byte <= 126:
            run.append(byte)
        else:
            if len(run) >= minimum:
                strings.append(run.decode("ascii"))
            run.clear()
    if len(run) >= minimum:
        strings.append(run.decode("ascii"))
    return strings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("save", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--grep", default="")
    parser.add_argument("--ooz", type=Path, default=DEFAULT_OOZ)
    args = parser.parse_args()

    blob = args.save.read_bytes()
    if not blob.startswith(b"EMSH"):
        raise SystemExit("Not an EMSH save")

    raw, chunks = decompress_proxy_chunks(blob, args.ooz)
    print(f"input={len(blob)} decompressed={len(raw)} chunks={len(chunks)}")
    for index, chunk in enumerate(chunks):
        print(f"chunk[{index}]={chunk}")

    if args.output:
        args.output.write_bytes(raw)
        print(f"wrote={args.output}")

    needle = args.grep.casefold()
    for value in printable_strings(raw):
        if not needle or needle in value.casefold():
            print(value)


if __name__ == "__main__":
    main()
