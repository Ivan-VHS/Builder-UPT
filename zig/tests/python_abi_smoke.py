import ctypes
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
libdir = root / "zig-out" / "lib"
if sys.platform == "win32":
    library_path = libdir / "ivhs_builder_upt_zig.dll"
elif sys.platform == "darwin":
    library_path = libdir / "libivhs_builder_upt_zig.dylib"
else:
    library_path = libdir / "libivhs_builder_upt_zig.so"
if not library_path.exists():
    raise SystemExit(f"Zig shared library was not built: {library_path}")

library = ctypes.CDLL(str(library_path))
library.ivhs_builder_upt_zig_abi_version.argtypes = []
library.ivhs_builder_upt_zig_abi_version.restype = ctypes.c_uint32
library.ivhs_builder_upt_validate_artifact_extent.argtypes = [
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)
]
library.ivhs_builder_upt_validate_artifact_extent.restype = ctypes.c_uint8

assert library.ivhs_builder_upt_zig_abi_version() == 1
end = ctypes.c_uint64()
assert library.ivhs_builder_upt_validate_artifact_extent(4096, 1024, 8192, ctypes.byref(end)) == 0
assert end.value == 5120
assert library.ivhs_builder_upt_validate_artifact_extent(8190, 4, 8192, ctypes.byref(end)) == 2
assert library.ivhs_builder_upt_validate_artifact_extent(0, 0, 0, ctypes.byref(end)) == 0
import hashlib
import os
import sys
import tempfile

os.environ["BUILDER_UPT_USE_ZIG_ARTIFACT_GUARD"] = "1"
sys.path.insert(0, str(root.parent))
from builder_upt.executor import sha256_file

payload = (b"builder-upt artifact range interop\n" * 8192) + b"tail"
with tempfile.TemporaryDirectory() as temporary:
    artifact = Path(temporary) / "verified.bin"
    artifact.write_bytes(payload)
    assert sha256_file(artifact) == hashlib.sha256(payload).hexdigest()
    empty = Path(temporary) / "empty.bin"
    empty.write_bytes(b"")
    assert sha256_file(empty) == hashlib.sha256(b"").hexdigest()

print("Builder-UPT Zig ctypes + artifact SHA-256 host integration: OK")
