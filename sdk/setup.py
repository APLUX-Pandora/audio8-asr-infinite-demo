"""Package the matched prebuilt native library; do not compile the engine during installation."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

from setuptools import setup
from setuptools.command.build_py import build_py
from setuptools.command.sdist import sdist
from setuptools.errors import SetupError
from wheel.bdist_wheel import bdist_wheel

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _build_payload import (
    check_native_licenses,
    check_shared_libraries,
    copy_native_licenses,
    pnpu_payload,
)


def check_release_version(version):
    header = (ROOT / "include/audio8_asr.h").read_text(encoding="utf-8")
    match = re.search(r'^#define A8_VERSION "([0-9]+\.[0-9]+\.[0-9]+)"$', header, re.MULTILINE)
    release = ROOT.parent / "VERSION"
    if not match or match[1] != version or (release.is_file() and release.read_text().strip() != version):
        raise SetupError("Python package version must match the SDK release version")


def checked_runtime(library):
    check_native_licenses(ROOT / "lib")
    pnpu_dir = ROOT / "lib/pnpu"
    pnpu_files = pnpu_payload(pnpu_dir)
    allowed = {
        library,
        *(pnpu_dir / name for name in pnpu_files),
    }
    check_shared_libraries((ROOT / "lib").rglob("*"), allowed)
    return pnpu_files


class SourceSDK(sdist):
    def run(self):
        check_release_version(self.distribution.get_version())
        pairing = json.loads((ROOT / "native-library.json").read_text())
        checked_runtime(ROOT / "lib" / pairing["filename"])
        super().run()


class BuildSDK(build_py):
    def run(self):
        check_release_version(self.distribution.get_version())
        pairing = json.loads((ROOT / "native-library.json").read_text())
        library = ROOT / "lib" / pairing["filename"]
        if not library.is_file():
            raise SetupError("Missing lib/libaudio8_asr.so: obtain the matching prebuilt SDK Release before installing")
        payload = library.read_bytes()
        if payload[:4] != b"\x7fELF" or int.from_bytes(payload[18:20], "little") != 183:
            raise SetupError("The packaged native library must be an AArch64 ELF")
        if hashlib.sha256(payload).hexdigest() != pairing["sha256"]:
            raise SetupError("Native library SHA256 does not match native-library.json; use the matched release")
        pnpu_dir = ROOT / "lib/pnpu"
        pnpu_files = checked_runtime(library)
        target = Path(self.build_lib) / "pandora_audio8_asr_infinite" / "lib"
        (target.parent / "runtime.py").unlink(missing_ok=True)
        super().run()
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(library, target / library.name)
        staged_pnpu = target / "pnpu"
        staged_pnpu.mkdir(parents=True, exist_ok=True)
        for name in sorted(pnpu_files):
            shutil.copy2(pnpu_dir / name, staged_pnpu / name)
        allowed = {
            target / library.name,
            *(staged_pnpu / name for name in pnpu_files),
        }
        check_shared_libraries(target.parent.rglob("*"), allowed)
        copy_native_licenses(ROOT / "lib", target)
        shutil.copy2(ROOT / "native-library.json", Path(self.build_lib) / "pandora_audio8_asr_infinite" / "native-library.json")


class LinuxAArch64Wheel(bdist_wheel):
    def finalize_options(self):
        super().finalize_options()
        self.root_is_pure = False
        self.plat_name = "linux_aarch64"

    def get_tag(self):
        return "py3", "none", "linux_aarch64"


setup(cmdclass={"build_py": BuildSDK, "bdist_wheel": LinuxAArch64Wheel, "sdist": SourceSDK})
