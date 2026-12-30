from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

MAX_PE_BYTES = 512 * 1024 * 1024
MAX_PE_SECTIONS = 96


class NativeArtifactError(ValueError):
    """A native-library artifact has invalid or unsupported binary metadata."""


def _read_exact(stream: Any, size: int, label: str) -> bytes:
    value = stream.read(size)
    if len(value) != size:
        raise NativeArtifactError(f"truncated native artifact while reading {label}")
    return value


def _inspect_pe(path: Path, file_size: int) -> dict[str, str]:
    with path.open("rb") as stream:
        dos = _read_exact(stream, 64, "DOS header")
        if dos[:2] != b"MZ":
            raise NativeArtifactError("DLL extension does not contain a DOS MZ header")
        pe_offset = struct.unpack_from("<I", dos, 0x3C)[0]
        if pe_offset > file_size - 24:
            raise NativeArtifactError("PE header offset is outside the file")
        stream.seek(pe_offset)
        header = _read_exact(stream, 24, "PE/COFF header")
        if header[:4] != b"PE\0\0":
            raise NativeArtifactError("DLL extension does not contain a PE signature")
        machine, sections = struct.unpack_from("<HH", header, 4)
        optional_size, characteristics = struct.unpack_from("<HH", header, 20)
        if sections > MAX_PE_SECTIONS:
            raise NativeArtifactError("PE section count exceeds the supported bound")
        if not characteristics & 0x2000:
            raise NativeArtifactError("PE image is not marked as a DLL")
        optional = _read_exact(stream, optional_size, "optional header")
        if len(optional) < 70:
            raise NativeArtifactError("PE optional header is too short")
        magic = struct.unpack_from("<H", optional, 0)[0]
        if magic == 0x10B:
            architecture = "x86"
            if machine != 0x14C:
                raise NativeArtifactError("PE machine and PE32 bitness do not match")
        elif magic == 0x20B:
            architecture_by_machine = {
                0x8664: "x86_64",
                0xAA64: "aarch64",
            }
            architecture = architecture_by_machine.get(machine, "unknown")
            if architecture == "unknown":
                raise NativeArtifactError("unsupported PE32+ machine for packaged DLL")
        else:
            raise NativeArtifactError("unsupported PE optional-header format")
        size_of_image = struct.unpack_from("<I", optional, 56)[0]
        if size_of_image == 0:
            raise NativeArtifactError("PE DLL has an empty SizeOfImage")
        section_table_size = sections * 40
        if stream.tell() + section_table_size > file_size:
            raise NativeArtifactError("PE section table is truncated")
        _read_exact(stream, section_table_size, "section table")
        return {
            "format": "pe-dll",
            "architecture": architecture,
            "size_of_image": str(size_of_image),
        }


def _inspect_elf(path: Path) -> dict[str, str]:
    with path.open("rb") as stream:
        header = _read_exact(stream, 20, "ELF header")
    if header[:4] != b"\x7fELF":
        raise NativeArtifactError("shared-object extension does not contain ELF magic")
    if header[4] not in (1, 2) or header[5] not in (1, 2):
        raise NativeArtifactError("unsupported ELF class or byte order")
    endian = "<" if header[5] == 1 else ">"
    image_type = struct.unpack_from(endian + "H", header, 16)[0]
    if image_type != 3:
        raise NativeArtifactError("ELF .so artifact is not an ET_DYN shared object")
    machine = struct.unpack_from(endian + "H", header, 18)[0]
    architectures = {
        3: "x86",
        62: "x86_64",
        40: "arm",
        183: "aarch64",
        243: "riscv",
    }
    return {"format": "elf-shared-object", "architecture": architectures.get(machine, "unknown")}


def _inspect_macho(path: Path) -> dict[str, str]:
    with path.open("rb") as stream:
        header = _read_exact(stream, 16, "Mach-O header")
    magic = header[:4]
    if magic in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf"):
        endian = ">"
    elif magic in (b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe"):
        endian = "<"
    else:
        raise NativeArtifactError("dylib extension does not contain a supported Mach-O header")
    cpu_type = struct.unpack_from(endian + "I", header, 4)[0]
    file_type = struct.unpack_from(endian + "I", header, 12)[0]
    if file_type != 6:
        raise NativeArtifactError("Mach-O .dylib artifact is not an MH_DYLIB image")
    architectures = {
        7: "x86",
        0x01000007: "x86_64",
        12: "arm",
        0x0100000C: "aarch64",
    }
    return {"format": "macho-dylib", "architecture": architectures.get(cpu_type, "unknown")}


def inspect_native_artifact(path: Path) -> dict[str, str] | None:
    """Inspect a DLL/SO/dylib header without loading or executing native code."""
    suffix = path.suffix.lower()
    if suffix not in {".dll", ".so", ".dylib"}:
        return None
    try:
        file_size = path.stat().st_size
        if file_size <= 0:
            raise NativeArtifactError("native library is empty")
        if suffix == ".dll":
            if file_size > MAX_PE_BYTES:
                raise NativeArtifactError("PE DLL exceeds the 512 MiB inspection limit")
            return _inspect_pe(path, file_size)
        if suffix == ".so":
            return _inspect_elf(path)
        return _inspect_macho(path)
    except OSError as exc:
        raise NativeArtifactError(f"cannot inspect native library {path}: {exc}") from exc
