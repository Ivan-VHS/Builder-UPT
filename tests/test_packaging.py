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



def test_package_creation_verifies_full_inventory_and_recursive_checksums(tmp_path):
    source = tmp_path / "src"
    (source / "nested").mkdir(parents=True)
    (source / "app.txt").write_text("hello", encoding="utf-8")
    (source / "nested" / "asset.dat").write_bytes(b"\\x00\\x01\\x02")
    destination = tmp_path / "release" / "app.zip"

    create_portable_zip(source, destination, version="2.0.0")
    archive_report = verify_portable_zip(destination)
    assert archive_report["valid"] is True
    assert archive_report["files"] == 2

    checksum_file = write_checksums(destination.parent)
    assert checksum_file.is_file()
    checksum_report = verify_checksums(destination.parent)
    assert checksum_report["valid"] is True
    assert checksum_report["files"] == 1

    (destination.parent / "nested").mkdir()
    (destination.parent / "nested" / "metadata.txt").write_text(
        "nested checksum input", encoding="utf-8"
    )
    write_checksums(destination.parent)
    assert verify_checksums(destination.parent)["files"] == 2

    (destination.parent / "nested" / "metadata.txt").write_text(
        "changed after sealing", encoding="utf-8"
    )
    import pytest
    from builder_upt.errors import PackageError
    with pytest.raises(PackageError, match="SHA-256 mismatch"):
        verify_checksums(destination.parent)


def test_reproducible_package_has_identical_sha256_for_same_inputs(tmp_path):
    source = tmp_path / "src"
    (source / "nested").mkdir(parents=True)
    (source / "app.txt").write_text("reproducible", encoding="utf-8")
    (source / "nested" / "data.bin").write_bytes(bytes(range(256)))

    first = create_portable_zip(
        source,
        tmp_path / "one.zip",
        product_name="Demo",
        version="1.0.0",
        platform="linux",
        arch="x64",
        reproducible=True,
    )
    if os.name == "posix":
        (source / "app.txt").chmod(0o755)
        (source / "nested" / "data.bin").chmod(0o600)
    second = create_portable_zip(
        source,
        tmp_path / "two.zip",
        product_name="Demo",
        version="1.0.0",
        platform="linux",
        arch="x64",
        reproducible=True,
    )
    assert first["sha256"] == second["sha256"]
    assert first["reproducible"] is True
    assert "created_at" not in first["manifest"]


def test_archive_verifier_rejects_unsafe_and_case_colliding_names(tmp_path):
    import pytest
    from builder_upt.errors import PackageError

    manifest = {
        "schema": "builder-upt.package-manifest.v1",
        "name": "Demo",
        "version": "1.0",
        "platform": "linux",
        "architecture": "x64",
        "created_at": "2026-01-01T00:00:00+00:00",
        "files": [],
    }
    unsafe = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(unsafe, "w") as archive:
        archive.writestr("../outside.txt", b"outside")
        archive.writestr("BUILDER-UPT-MANIFEST.json", json.dumps(manifest))
    with pytest.raises(PackageError, match="unsafe ZIP path"):
        verify_portable_zip(unsafe)

    collision = tmp_path / "case-collision.zip"
    with zipfile.ZipFile(collision, "w") as archive:
        archive.writestr("App.bin", b"a")
        archive.writestr("app.BIN", b"b")
        archive.writestr("BUILDER-UPT-MANIFEST.json", json.dumps(manifest))
    with pytest.raises(PackageError, match="case-colliding"):
        verify_portable_zip(collision)


def test_package_file_count_limit_is_enforced(tmp_path, monkeypatch):
    import pytest
    import builder_upt.packaging as packaging
    from builder_upt.errors import PackageError

    source = tmp_path / "src"
    source.mkdir()
    (source / "a.bin").write_bytes(b"a")
    (source / "b.bin").write_bytes(b"b")
    monkeypatch.setattr(packaging, "MAX_PACKAGE_FILES", 1)
    with pytest.raises(PackageError, match="file limit"):
        create_portable_zip(source, tmp_path / "release.zip")
    assert not (tmp_path / "release.zip").exists()



def test_checksum_writer_rejects_manifests_larger_than_verifier_limit(tmp_path, monkeypatch):
    import pytest
    import builder_upt.packaging as packaging
    from builder_upt.errors import PackageError

    (tmp_path / "payload.bin").write_bytes(b"payload")
    monkeypatch.setattr(packaging, "MAX_MANIFEST_BYTES", 16)
    with pytest.raises(PackageError, match="verification limit"):
        packaging.write_checksums(tmp_path)
    assert not (tmp_path / "SHA256SUMS.txt").exists()



def test_checksum_inventory_includes_tmp_files_instead_of_ignoring_them(tmp_path):
    from builder_upt.packaging import verify_checksums, write_checksums

    transient_named_file = tmp_path / "payload.tmp"
    transient_named_file.write_bytes(b"this is still a real release file")
    write_checksums(tmp_path)
    report = verify_checksums(tmp_path)
    assert report["files"] == 1

    transient_named_file.write_bytes(b"changed")
    import pytest
    from builder_upt.errors import PackageError
    with pytest.raises(PackageError, match="SHA-256 mismatch"):
        verify_checksums(tmp_path)


def test_checksum_writer_rejects_symbolic_links_in_release_tree(tmp_path):
    import pytest
    from builder_upt.errors import PackageError
    from builder_upt.packaging import write_checksums

    target = tmp_path / "target.bin"
    target.write_bytes(b"target")
    link = tmp_path / "linked.bin"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(PackageError, match="symbolic link"):
        write_checksums(tmp_path)
    assert not (tmp_path / "SHA256SUMS.txt").exists()



def test_package_and_checksum_roots_reject_symbolic_links(tmp_path):
    import pytest
    from builder_upt.errors import PackageError
    from builder_upt.packaging import verify_checksums

    real = tmp_path / "real"
    real.mkdir()
    (real / "payload.bin").write_bytes(b"payload")
    source_link = tmp_path / "source-link"
    checksum_link = tmp_path / "checksum-link"
    try:
        source_link.symlink_to(real, target_is_directory=True)
        checksum_link.symlink_to(real, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")

    with pytest.raises(PackageError, match="source root"):
        create_portable_zip(source_link, tmp_path / "package.zip")
    with pytest.raises(PackageError, match="Checksum root"):
        write_checksums(checksum_link)
    with pytest.raises(PackageError, match="Checksum root"):
        verify_checksums(checksum_link)



def test_checksum_tree_enforces_per_file_and_total_byte_limits(tmp_path, monkeypatch):
    import pytest
    import builder_upt.packaging as packaging
    from builder_upt.errors import PackageError

    (tmp_path / "large.bin").write_bytes(b"1234")
    monkeypatch.setattr(packaging, "MAX_FILE_BYTES", 3)
    with pytest.raises(PackageError, match="1 GiB limit"):
        packaging.write_checksums(tmp_path)

    (tmp_path / "large.bin").unlink()
    (tmp_path / "one.bin").write_bytes(b"123")
    (tmp_path / "two.bin").write_bytes(b"456")
    monkeypatch.setattr(packaging, "MAX_FILE_BYTES", 10)
    monkeypatch.setattr(packaging, "MAX_PACKAGE_EXPANDED_BYTES", 5)
    with pytest.raises(PackageError, match="2 GiB total-size"):
        packaging.write_checksums(tmp_path)



def test_package_manifest_defaults_to_canonical_application_version(tmp_path):
    from builder_upt import __version__

    source = tmp_path / "source"
    source.mkdir()
    (source / "app.txt").write_text("package version", encoding="utf-8")
    report = create_portable_zip(source, tmp_path / "app.zip")
    assert report["manifest"]["version"] == __version__
