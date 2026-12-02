"""Inject the legitimately earned garage keys into The Spotter's player save.

The input is never overwritten. Output preserves the game's Oodle compression
and receives the XXH3 footer checksum required by the EMS container reader.
"""

from __future__ import annotations

import argparse
import ctypes
import struct
from pathlib import Path

import xxhash

from ems_inspect import UE_COMPRESSED_TAG, decompress_proxy_chunks


KEY_NAMES = ("Garage Key", "Gun Cage Key")
OODLE_DLL = Path(__file__).resolve().parent / "retoc_cli" / "oo2core_9_win64.dll"


def read_fstring(data: bytes, offset: int) -> tuple[str, int]:
    length = struct.unpack_from("<i", data, offset)[0]
    if length <= 0:
        raise ValueError(f"Unsupported FString length {length} at 0x{offset:x}")
    start = offset + 4
    end = start + length
    if end > len(data) or data[end - 1] != 0:
        raise ValueError(f"Invalid FString at 0x{offset:x}")
    return data[start : end - 1].decode("utf-8"), end


def encode_fstring(value: str) -> bytes:
    encoded = value.encode("utf-8") + b"\0"
    return struct.pack("<i", len(encoded)) + encoded


def patch_inventory(raw: bytes, requested: tuple[str, ...]) -> tuple[bytes, list[str]]:
    marker = b"\x06\0\0\0Items\0\x0e\0\0\0ArrayProperty\0"
    property_start = raw.find(marker)
    if property_start < 0 or raw.find(marker, property_start + 1) >= 0:
        raise ValueError("Could not identify one unique player Items array")

    cursor = property_start + len(marker)
    unknown = struct.unpack_from("<I", raw, cursor)[0]
    cursor += 4
    inner_type, cursor = read_fstring(raw, cursor)
    if unknown != 1 or inner_type != "NameProperty":
        raise ValueError("Unexpected Items property layout")

    array_index = struct.unpack_from("<I", raw, cursor)[0]
    size_offset = cursor + 4
    old_size = struct.unpack_from("<I", raw, size_offset)[0]
    guid_flag_offset = size_offset + 4
    count_offset = guid_flag_offset + 1
    if array_index != 0 or raw[guid_flag_offset] != 0:
        raise ValueError("Unexpected Items property metadata")

    old_count = struct.unpack_from("<I", raw, count_offset)[0]
    cursor = count_offset + 4
    existing: list[str] = []
    for _ in range(old_count):
        value, cursor = read_fstring(raw, cursor)
        existing.append(value)
    if cursor - count_offset != old_size:
        raise ValueError(
            f"Items size mismatch: tag={old_size}, parsed={cursor - count_offset}"
        )

    added = [name for name in requested if name not in existing]
    if not added:
        return raw, []
    insertion = b"".join(encode_fstring(name) for name in added)
    delta = len(insertion)

    patched = bytearray(raw[:cursor] + insertion + raw[cursor:])
    struct.pack_into("<I", patched, size_offset, old_size + delta)
    struct.pack_into("<I", patched, count_offset, old_count + len(added))

    component_marker = raw.rfind(b"TJBO", 0, property_start)
    if component_marker < 4:
        raise ValueError("Owning inventory component header not found")
    component_size = struct.unpack_from("<I", patched, component_marker - 4)[0]
    struct.pack_into("<I", patched, component_marker - 4, component_size + delta)

    total_size = struct.unpack_from("<I", patched, 0)[0]
    if total_size != len(raw) - 4:
        raise ValueError("Unexpected top-level player-save length")
    struct.pack_into("<I", patched, 0, total_size + delta)
    return bytes(patched), added


def compress_oodle(raw: bytes, dll_path: Path = OODLE_DLL) -> bytes:
    if not dll_path.is_file():
        raise FileNotFoundError(f"Oodle DLL not found: {dll_path}")
    dll = ctypes.WinDLL(str(dll_path))
    compress = dll.OodleLZ_Compress
    compress.argtypes = [
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_ssize_t,
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_ssize_t,
    ]
    compress.restype = ctypes.c_ssize_t

    source = ctypes.create_string_buffer(raw)
    output = ctypes.create_string_buffer(len(raw) + 65536)
    written = compress(8, source, len(raw), output, 4, None, None, None, None, 0)
    if written <= 0 or written > len(output):
        raise ValueError(f"Oodle compression failed: {written}")
    return output.raw[:written]


def encode_proxy(raw: bytes, max_chunk: int = 131072) -> bytes:
    encoded = bytearray()
    for start in range(0, len(raw), max_chunk):
        chunk = raw[start : start + max_chunk]
        payload = compress_oodle(chunk)
        encoded += UE_COMPRESSED_TAG
        encoded += struct.pack("<I", 0x22222222)
        encoded += struct.pack("<Q", max_chunk)
        encoded += b"\x02"
        encoded += struct.pack("<QQ", len(payload), len(chunk))
        encoded += struct.pack("<QQ", len(payload), len(chunk))
        encoded += payload
    return bytes(encoded)


def rebuild_emsh(original: bytes, raw: bytes) -> bytes:
    first_proxy = original.find(UE_COMPRESSED_TAG)
    footer = original.rfind(b"EMSF")
    if first_proxy < 0 or footer < first_proxy or footer + 8 != len(original):
        raise ValueError("Unexpected EMSH container layout")
    header = bytearray(original[:first_proxy])
    proxy = encode_proxy(raw)
    if len(header) < 84:
        raise ValueError("EMSH header is too short")
    struct.pack_into("<I", header, 0x50, len(proxy))
    checksum = xxhash.xxh3_64_intdigest(proxy) & 0xFFFFFFFF
    return bytes(header) + proxy + b"EMSF" + struct.pack("<I", checksum)


def validate_footer(blob: bytes) -> None:
    first_proxy = blob.find(UE_COMPRESSED_TAG)
    footer = blob.rfind(b"EMSF")
    if first_proxy < 0 or footer < first_proxy or footer + 8 != len(blob):
        raise ValueError("Unexpected EMSH container layout")
    expected = struct.unpack_from("<I", blob, footer + 4)[0]
    actual = xxhash.xxh3_64_intdigest(blob[first_proxy:footer]) & 0xFFFFFFFF
    if actual != expected:
        raise ValueError(
            f"Invalid EMS footer checksum: expected=0x{expected:08x} actual=0x{actual:08x}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("keys", nargs="*")
    args = parser.parse_args()

    original = args.input.read_bytes()
    validate_footer(original)
    raw, _ = decompress_proxy_chunks(original)
    requested = tuple(args.keys) if args.keys else KEY_NAMES
    unknown = [name for name in requested if name not in KEY_NAMES]
    if unknown:
        raise SystemExit(f"Unknown key name(s): {unknown}; choices={KEY_NAMES}")
    patched_raw, added = patch_inventory(raw, requested)
    rebuilt = rebuild_emsh(original, patched_raw)
    args.output.write_bytes(rebuilt)

    verified_raw, _ = decompress_proxy_chunks(rebuilt)
    if verified_raw != patched_raw:
        args.output.unlink(missing_ok=True)
        raise SystemExit("Round-trip verification failed; output removed")
    validate_footer(rebuilt)
    print(f"added={added}")
    print(f"raw={len(raw)}->{len(patched_raw)} container={len(original)}->{len(rebuilt)}")
    print(f"wrote={args.output}")


if __name__ == "__main__":
    main()
