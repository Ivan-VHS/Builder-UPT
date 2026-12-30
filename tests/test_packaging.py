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

def test_package_is_reproducible_when_source_mtimes_change(tmp_path):
    import os
    import time

    source = tmp_path / "src"
    source.mkdir()
    artifact = source / "app.bin"
    artifact.write_bytes(b"stable release payload")
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"

    create_portable_zip(source, first, product_name="demo", version="1.2.3",
                        platform="linux", arch="x64")
    os.utime(artifact, (time.time() + 120, time.time() + 120))
    create_portable_zip(source, second, product_name="demo", version="1.2.3",
                        platform="linux", arch="x64")

    assert first.read_bytes() == second.read_bytes()


def test_package_destination_cannot_be_inside_source_tree(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    source = tmp_path / "src"
    source.mkdir()
    (source / "app.txt").write_text("hello", encoding="utf-8")
    with pytest.raises(PackageError, match="outside the source tree"):
        create_portable_zip(source, source / "release.zip")


def test_source_date_epoch_is_recorded_deterministically(tmp_path, monkeypatch):
    source = tmp_path / "src"
    source.mkdir()
    (source / "app.txt").write_text("hello", encoding="utf-8")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1704067200")
    result = create_portable_zip(source, tmp_path / "epoch.zip")
    assert result["manifest"]["source_date_epoch"] == 1704067200
    assert result["manifest"]["created_at"] == "2024-01-01T00:00:00+00:00"
    assert result["manifest"]["reproducible"] is True


def test_invalid_source_date_epoch_is_rejected(tmp_path, monkeypatch):
    import pytest
    from builder_upt.errors import PackageError

    source = tmp_path / "src"
    source.mkdir()
    (source / "app.txt").write_text("hello", encoding="utf-8")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "not-an-epoch")
    with pytest.raises(PackageError, match="SOURCE_DATE_EPOCH"):
        create_portable_zip(source, tmp_path / "invalid.zip")

def test_package_verifier_detects_tampered_file_and_extra_entry(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    source = tmp_path / "src"
    source.mkdir()
    (source / "app.txt").write_text("original", encoding="utf-8")
    good = tmp_path / "good.zip"
    create_portable_zip(source, good)

    tampered = tmp_path / "tampered.zip"
    with zipfile.ZipFile(good, "r") as original, zipfile.ZipFile(tampered, "w") as changed:
        for name in original.namelist():
            data = original.read(name)
            if name == "app.txt":
                data = b"modified"
            changed.writestr(name, data)
    with pytest.raises(PackageError, match="SHA-256 mismatch|size mismatch"):
        verify_portable_zip(tampered)

    extra = tmp_path / "extra.zip"
    with zipfile.ZipFile(good, "r") as original, zipfile.ZipFile(extra, "w") as changed:
        for name in original.namelist():
            changed.writestr(name, original.read(name))
        changed.writestr("untracked.bin", b"extra")
    with pytest.raises(PackageError, match="inventory mismatch"):
        verify_portable_zip(extra)


def test_package_verifier_rejects_duplicate_and_unsafe_paths(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    source = tmp_path / "src"
    source.mkdir()
    (source / "app.txt").write_text("original", encoding="utf-8")
    good = tmp_path / "good.zip"
    create_portable_zip(source, good)
    malformed = tmp_path / "malformed.zip"
    with zipfile.ZipFile(good, "r") as original, zipfile.ZipFile(malformed, "w") as changed:
        for name in original.namelist():
            changed.writestr(name, original.read(name))
        changed.writestr("../escape", b"unsafe")
    with pytest.raises(PackageError, match="unsafe archive path"):
        verify_portable_zip(malformed)

def test_checksum_manifest_verifies_exact_file_inventory_and_digests(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    output = tmp_path / "dist"
    output.mkdir()
    (output / "app.zip").write_bytes(b"archive")
    (output / "receipt.json").write_text('{"ok":true}', encoding="utf-8")
    write_checksums(output)
    assert verify_checksums(output) == {"valid": True, "files": 2}

    (output / "receipt.json").write_text('{"ok":false}', encoding="utf-8")
    with pytest.raises(PackageError, match="SHA-256 mismatch"):
        verify_checksums(output)


def test_checksum_manifest_detects_undeclared_artifacts(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    output = tmp_path / "dist"
    output.mkdir()
    (output / "app.zip").write_bytes(b"archive")
    write_checksums(output)
    (output / "extra.bin").write_bytes(b"unexpected")
    with pytest.raises(PackageError, match="inventory mismatch"):
        verify_checksums(output)


def test_checksum_manifest_rejects_path_traversal(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    output = tmp_path / "dist"
    output.mkdir()
    (output / "app.zip").write_bytes(b"archive")
    digest = "0" * 64
    (output / "SHA256SUMS.txt").write_text(f"{digest}  ../outside.bin\\n", encoding="utf-8")
    with pytest.raises(PackageError, match="invalid or duplicate"):
        verify_checksums(output)



def test_checksum_manifest_covers_nested_files_and_regular_temp_files(tmp_path):
    output = tmp_path / "dist"
    nested = output / "nested" / "release"
    nested.mkdir(parents=True)
    (output / "app.zip").write_bytes(b"archive")
    (nested / "app.exe").write_bytes(b"binary")
    (output / "previous.tmp").write_text("kept as a real artifact", encoding="utf-8")

    write_checksums(output)

    assert verify_checksums(output) == {"valid": True, "files": 3}


def test_checksum_manifest_rejects_control_characters_in_paths(tmp_path):
    import pytest
    from builder_upt.errors import PackageError
    from builder_upt.packaging import _safe_archive_path, write_checksums

    assert not _safe_archive_path("bad" + chr(10) + "name.bin")
    assert not _safe_archive_path("bad" + chr(0) + "name.bin")
    assert not _safe_archive_path("bad" + chr(127) + "name.bin")

    import os
    if os.name == "nt":
        pytest.skip("Windows filenames cannot contain control characters")

    output = tmp_path / "dist"
    output.mkdir()
    bad_name = output / ("invalid" + chr(10) + "name.bin")
    bad_name.write_bytes(b"invalid path")
    with pytest.raises(PackageError, match="Unsafe path"):
        write_checksums(output)
