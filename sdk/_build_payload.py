"""Validate the native files selected for pure-PNPU SDK packaging."""
from pathlib import Path
import re
import shutil

_SHARED_LIBRARY = re.compile(r"\.so(?:\.|$)")
NATIVE_LICENSES = (
    "LICENSE",
    "LICENSE.zh-CN.txt",
    "THIRD_PARTY_NOTICES.txt",
    "LICENSES/Apache-2.0.txt",
    "LICENSES/Silero-VAD-MIT.txt",
    "LICENSES/llama-cpp-MIT.txt",
)
PNPU_EXPECTED_LIBS = (
    "libggml-htp-v73.so",
    "libggml-htp-v75.so",
    "libggml-htp-v79.so",
    "libggml-htp-v81.so",
    "libggml-htp-v85.so",
)


def check_native_licenses(lib):
    missing = [name for name in NATIVE_LICENSES if not (lib / name).is_file()]
    if missing:
        raise ValueError("Missing required native SDK licenses/notices: " + ", ".join(missing))


def copy_native_licenses(source, destination):
    for name in NATIVE_LICENSES:
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, output)


def pnpu_payload(pnpu_dir):
    if not pnpu_dir.is_dir() or pnpu_dir.is_symlink():
        raise ValueError("Missing lib/pnpu directory")
    expected = {Path(name) for name in PNPU_EXPECTED_LIBS}
    paths = list(pnpu_dir.rglob("*"))
    actual = {p.relative_to(pnpu_dir) for p in paths if p.is_file() or p.is_symlink()}
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    symlinks = sorted(p.relative_to(pnpu_dir) for p in paths if p.is_symlink())
    if missing or unexpected or symlinks:
        raise ValueError(f"PNPU payload mismatch: missing={missing}, extra={unexpected}, symlinks={symlinks}")
    return expected


def check_shared_libraries(paths, allowed):
    extra = sorted(path for path in paths if _SHARED_LIBRARY.search(path.name) and path not in allowed)
    if extra:
        raise ValueError("Shared libraries outside the SDK inventory: " + ", ".join(map(str, extra)))
