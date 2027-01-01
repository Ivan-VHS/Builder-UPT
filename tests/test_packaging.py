import os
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



def test_portable_zip_is_reproducible_when_source_mtime_changes(tmp_path):
    import os

    source = tmp_path / "src"
    source.mkdir()
    payload = source / "app.bin"
    payload.write_bytes(b"stable artifact bytes")
    first = tmp_path / "release-a" / "app.zip"
    second = tmp_path / "release-b" / "app.zip"

    os.utime(payload, (1_700_000_000, 1_700_000_000))
    first_result = create_portable_zip(source, first, version="1.2.3", platform="linux", arch="x64")
    os.utime(payload, (1_800_000_000, 1_800_000_000))
    second_result = create_portable_zip(source, second, version="1.2.3", platform="linux", arch="x64")

    assert first_result["sha256"] == second_result["sha256"]


def test_checksums_cover_nested_files_and_detect_changes(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    release = tmp_path / "release"
    nested = release / "nested"
    nested.mkdir(parents=True)
    (release / "app.bin").write_bytes(b"application")
    (nested / "symbols.pdb").write_bytes(b"debug symbols")

    manifest = write_checksums(release)
    assert manifest.is_file()
    verified = verify_checksums(release)
    assert verified["valid"] is True
    assert verified["files"] == 2

    (nested / "symbols.pdb").write_bytes(b"tampered symbols")
    with pytest.raises(PackageError, match="Checksum mismatch"):
        verify_checksums(release)


def test_checksums_reject_unlisted_files(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    release = tmp_path / "release"
    release.mkdir()
    (release / "app.bin").write_bytes(b"application")
    write_checksums(release)
    (release / "unexpected.bin").write_bytes(b"unexpected")

    with pytest.raises(PackageError, match="Checksum inventory mismatch"):
        verify_checksums(release)
