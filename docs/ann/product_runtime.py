"""Pinned package-relative CPU engine custody; never downloads or starts code."""
from pathlib import Path
import tempfile
import shutil
import ggml_native_probe as native
import real_model_probe as real
from product_settings import safe_chain

ROOT = Path(__file__).resolve().parents[2]
LICENSE_SHA = "94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d"

def bundled_archive(root=ROOT):
    return root / "engine" / native.ASSET

def verify_archive(path):
    safe_chain(path)
    if not path.is_file() or not 0 < path.stat().st_size <= native.MAX_ARCHIVE:
        raise ValueError("HOLD_RUNTIME_MISSING")
    if native.file_sha(path) != native.ARCHIVE_SHA:
        raise ValueError("HOLD_ARCHIVE_DIGEST")
    return path

def stage_engine(archive, license_path, folder):
    """Build-time verification of exact bytes, layout, server and notices."""
    verify_archive(archive)
    safe_chain(license_path)
    if native.file_sha(license_path) != LICENSE_SHA:
        raise ValueError("HOLD_RUNTIME_LICENSE")
    with tempfile.TemporaryDirectory() as tmp:
        extracted = native.extract_verified(archive, Path(tmp))
        if native.file_sha(extracted / "llama-server.exe") != real.SERVER_SHA:
            raise ValueError("HOLD_PINNED_SERVER_DIGEST")
        if not (extracted / "LICENSE-LLVM-OpenMP").is_file():
            raise ValueError("HOLD_RUNTIME_LICENSE")
        folder.mkdir()
        shutil.copyfile(archive, folder / native.ASSET)
        verify_archive(folder / native.ASSET)
        shutil.copyfile(license_path, folder / "LICENSE-llama.cpp.txt")
        if native.file_sha(folder / "LICENSE-llama.cpp.txt") != LICENSE_SHA:
            raise ValueError("HOLD_RUNTIME_LICENSE")
        shutil.copyfile(extracted / "LICENSE-LLVM-OpenMP", folder / "LICENSE-LLVM-OpenMP")

def runtime_status(path):
    try:
        verify_archive(path)
        return "CPU_ARCHIVE_IDENTITY_MATCH_NOT_ADMITTED"
    except (OSError, ValueError):
        return "HOLD_ARCHIVE_DIGEST" if path.is_file() else "HOLD_RUNTIME_MISSING"


def assemble_custody(folder, target):
    """Reassemble verified, bounded numbered Git custody chunks; no network."""
    parts=sorted(folder.glob("cpu.b13667.part.*"))
    if not parts or len(parts)>256 or [p.name for p in parts]!=[
            f"cpu.b13667.part.{i:03d}" for i in range(len(parts))]:
        raise ValueError("HOLD_RUNTIME_CUSTODY_PARTS")
    total=0
    with target.open("xb") as out:
        for i,part in enumerate(parts):
            safe_chain(part)
            size=part.stat().st_size
            if not part.is_file() or not 0<size<=614400 or (i<len(parts)-1 and size!=614400):
                raise ValueError("HOLD_RUNTIME_CUSTODY_PART_SIZE")
            total+=size
            if total>native.MAX_ARCHIVE:raise ValueError("HOLD_ARCHIVE_SIZE")
            with part.open("rb") as src:
                data=src.read(614401)
            if len(data)!=size:raise ValueError("HOLD_RUNTIME_CUSTODY_CHANGED")
            out.write(data)
    return verify_archive(target)

VULKAN_ASSET="llama-b13667-bin-win-vulkan-x64.zip"


def stage_vulkan(path, folder):
    import gpu_offload
    safe_chain(path)
    with tempfile.TemporaryDirectory() as tmp:
        root=native.extract_verified(path,Path(tmp),vulkan=True)
        gpu_offload.verify_dll(root)
        if native.file_sha(root/"llama-server.exe")!=real.SERVER_SHA:
            raise ValueError("HOLD_PINNED_SERVER_DIGEST")
        if native.file_sha(root/"LICENSE-LLVM-OpenMP")!=native.file_sha(folder/"LICENSE-LLVM-OpenMP"):
            raise ValueError("HOLD_RUNTIME_LICENSE")
        target=folder/VULKAN_ASSET
        shutil.copyfile(path,target)
        if native.file_sha(target)!=native.VULKAN_SHA:
            raise ValueError("HOLD_VULKAN_CUSTODY")
