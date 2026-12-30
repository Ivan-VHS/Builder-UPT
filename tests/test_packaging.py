import json
import zipfile
from builder_upt.packaging import create_portable_zip, verify_portable_zip, write_checksums, verify_checksums

def test_portable_package_filters_secrets_and_hashes(tmp_path):
    source=tmp_path/"src"; source.mkdir()
    (source/"app.txt").write_text("hello", encoding="utf-8")
    (source/".env").write_text("TOKEN=secret", encoding="utf-8")
    (source/"private.pem").write_text("PRIVATE KEY", encoding="utf-8")
    (source/"node_modules").mkdir(); (source/"node_modules"/"junk.txt").write_text("x")
    destination=tmp_path/"release"/"app.zip"
    result=create_portable_zip(source, destination, version="1.2.3", platform="linux", arch="x64")
    assert destination.exists() and result["sha256"]
    assert verify_portable_zip(destination)["valid"] is True
    with zipfile.ZipFile(destination) as archive:
        names=set(archive.namelist())
        assert "app.txt" in names
        assert ".env" not in names and "private.pem" not in names
        assert "node_modules/junk.txt" not in names
        manifest=json.loads(archive.read("BUILDER-UPT-MANIFEST.json"))
        assert manifest["version"] == "1.2.3"


def test_package_cannot_be_created_inside_source_tree(tmp_path):
    import pytest
    from builder_upt.errors import PackageError
    source = tmp_path / "src"
    source.mkdir()
    (source / "app.txt").write_text("ok", encoding="utf-8")
    with pytest.raises(PackageError, match="outside the source tree"):
        create_portable_zip(source, source / "dist" / "app.zip")


def _write_pe_dll(path):
    import struct

    data = bytearray(0x400)
    struct.pack_into("<H", data, 0, 0x5A4D)
    struct.pack_into("<I", data, 0x3C, 0x80)
    struct.pack_into("<I", data, 0x80, 0x00004550)
    struct.pack_into("<H", data, 0x84, 0x8664)
    struct.pack_into("<H", data, 0x86, 1)
    struct.pack_into("<H", data, 0x94, 0xF0)
    struct.pack_into("<H", data, 0x96, 0x2002)
    struct.pack_into("<H", data, 0x98, 0x20B)
    struct.pack_into("<I", data, 0x98 + 56, 0x2000)
    section = 0x98 + 0xF0
    struct.pack_into("<I", data, section + 8, 0x200)
    struct.pack_into("<I", data, section + 12, 0x1000)
    struct.pack_into("<I", data, section + 16, 0x200)
    struct.pack_into("<I", data, section + 20, 0x200)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def test_portable_package_inventories_valid_dlls(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    _write_pe_dll(source / "plugins" / "native.dll")
    destination = tmp_path / "release" / "app.zip"

    result = create_portable_zip(source, destination, platform="windows", arch="x64")
    assert verify_portable_zip(destination)["valid"] is True
    native = result["manifest"]["native_libraries"]
    assert native == [{
        "path": "plugins/native.dll",
        "format": "pe-dll",
        "architecture": "x86_64",
        "size_of_image": "8192",
    }]


def test_portable_package_rejects_invalid_dll_payload(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    source = tmp_path / "src"
    source.mkdir()
    (source / "plugin.dll").write_bytes(bytes(64))
    with pytest.raises(PackageError, match="DOS MZ"):
        create_portable_zip(source, tmp_path / "release" / "app.zip")


def test_native_artifact_requires_shared_object_file_type(tmp_path):
    import pytest
    from builder_upt.native_artifacts import NativeArtifactError, inspect_native_artifact

    elf = bytearray(20)
    elf[:4] = b"\\x7fELF"
    elf[4] = 2
    elf[5] = 1
    elf[16:18] = (2).to_bytes(2, "little")  # ET_EXEC, not ET_DYN
    elf[18:20] = (62).to_bytes(2, "little")
    path = tmp_path / "not-a-library.so"
    path.write_bytes(elf)
    with pytest.raises(NativeArtifactError, match="ET_DYN"):
        inspect_native_artifact(path)


def test_native_artifact_requires_macho_dylib_file_type(tmp_path):
    import pytest
    from builder_upt.native_artifacts import NativeArtifactError, inspect_native_artifact

    macho = bytearray(16)
    macho[:4] = b"\\xcf\\xfa\\xed\\xfe"  # little-endian 64-bit Mach-O
    macho[4:8] = (0x01000007).to_bytes(4, "little")
    macho[12:16] = (2).to_bytes(4, "little")  # MH_EXECUTE, not MH_DYLIB
    path = tmp_path / "not-a-library.dylib"
    path.write_bytes(macho)
    with pytest.raises(NativeArtifactError, match="MH_DYLIB"):
        inspect_native_artifact(path)
