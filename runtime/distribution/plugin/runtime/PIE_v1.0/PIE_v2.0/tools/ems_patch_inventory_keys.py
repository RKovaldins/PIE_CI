"""Add real key object slots to The Spotter's structured player inventory."""

from __future__ import annotations

import argparse
import struct
from pathlib import Path

from ems_inspect import decompress_proxy_chunks
from ems_patch_keys import encode_fstring, read_fstring, rebuild_emsh


ITEM_COUNT = "ItemCount_12_6D110DE04648A4B550AE68B7B1B51455"
ITEM_KG = "ItemKg_9_A1C2611E48173BA29039FD8D719C9EEC"
ITEM_MAIN = "ItemMain_8_FD1C9E89489AA394379958813F9572CC"
INVENTORY_ROOT = "/Game/FirstPerson/Blueprints/Inventory/"
KEY_OBJECTS = ("Ingot_GarageKey", "Ingot_GunCageKey")


def property_tag(name: str, kind: str, payload: bytes) -> bytes:
    return (
        encode_fstring(name)
        + encode_fstring(kind)
        + struct.pack("<II", 0, len(payload))
        + b"\0"
        + payload
    )


def inventory_slot(object_name: str) -> bytes:
    object_payload = (
        encode_fstring(INVENTORY_ROOT + object_name)
        + encode_fstring(object_name)
        + struct.pack("<I", 0)
    )
    return b"".join(
        (
            property_tag(ITEM_COUNT, "IntProperty", struct.pack("<i", 1)),
            property_tag(ITEM_KG, "DoubleProperty", struct.pack("<d", 0.0)),
            property_tag(ITEM_MAIN, "ObjectProperty", object_payload),
            encode_fstring("None"),
        )
    )


def locate_slot_array(raw: bytes) -> tuple[int, int, int, int]:
    marker = encode_fstring("STR_InvSlot") + encode_fstring("ArrayProperty")
    start = raw.find(marker)
    if start < 0 or raw.find(marker, start + 1) >= 0:
        raise ValueError("Could not identify one unique STR_InvSlot array")
    cursor = start + len(marker)
    if struct.unpack_from("<I", raw, cursor)[0] != 1:
        raise ValueError("Unexpected slot-array metadata (1)")
    cursor += 4
    inner, cursor = read_fstring(raw, cursor)
    if inner != "StructProperty" or struct.unpack_from("<I", raw, cursor)[0] != 2:
        raise ValueError("Unexpected slot-array inner type")
    cursor += 4
    struct_name, cursor = read_fstring(raw, cursor)
    if struct_name != "STR_InvSlot" or struct.unpack_from("<I", raw, cursor)[0] != 1:
        raise ValueError("Unexpected slot struct")
    cursor += 4
    struct_path, cursor = read_fstring(raw, cursor)
    if not struct_path.endswith("/STR_InvSlot"):
        raise ValueError("Unexpected slot struct path")
    cursor += 4  # zero metadata
    _, cursor = read_fstring(raw, cursor)  # struct GUID string
    cursor += 4  # array index
    size_offset = cursor
    data_size = struct.unpack_from("<I", raw, size_offset)[0]
    cursor += 4
    if raw[cursor] != 0:
        raise ValueError("Unexpected property GUID flag")
    count_offset = cursor + 1
    count = struct.unpack_from("<I", raw, count_offset)[0]
    data_end = count_offset + data_size
    if data_end > len(raw):
        raise ValueError("Slot array extends past save data")
    return size_offset, count_offset, count, data_end


def patch_slots(raw: bytes, objects: tuple[str, ...]) -> tuple[bytes, list[str]]:
    size_offset, count_offset, old_count, data_end = locate_slot_array(raw)
    added = [name for name in objects if name.encode() not in raw]
    insertion = b"".join(inventory_slot(name) for name in added)
    if not insertion:
        return raw, []
    delta = len(insertion)
    patched = bytearray(raw[:data_end] + insertion + raw[data_end:])
    old_size = struct.unpack_from("<I", raw, size_offset)[0]
    struct.pack_into("<I", patched, size_offset, old_size + delta)
    struct.pack_into("<I", patched, count_offset, old_count + len(added))

    component_marker = raw.rfind(b"TJBO", 0, size_offset)
    if component_marker < 4:
        raise ValueError("Owning inventory component header not found")
    component_size = struct.unpack_from("<I", raw, component_marker - 4)[0]
    struct.pack_into("<I", patched, component_marker - 4, component_size + delta)
    if struct.unpack_from("<I", raw, 0)[0] != len(raw) - 4:
        raise ValueError("Unexpected top-level player-save length")
    struct.pack_into("<I", patched, 0, len(patched) - 4)
    return bytes(patched), added


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    original = args.input.read_bytes()
    raw, _ = decompress_proxy_chunks(original)
    patched_raw, added = patch_slots(raw, KEY_OBJECTS)
    rebuilt = rebuild_emsh(original, patched_raw)
    args.output.write_bytes(rebuilt)
    verified, _ = decompress_proxy_chunks(rebuilt)
    if verified != patched_raw:
        args.output.unlink(missing_ok=True)
        raise SystemExit("Round-trip verification failed; output removed")
    _, _, count, _ = locate_slot_array(verified)
    print(f"added={added} slot_count={count}")
    print(f"raw={len(raw)}->{len(patched_raw)} container={len(original)}->{len(rebuilt)}")
    print(f"wrote={args.output}")


if __name__ == "__main__":
    main()
