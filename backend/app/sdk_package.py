"""Package the Python SDK so the dashboard can hand users an installable file.

The SDK is not on PyPI yet, and telling someone to clone a repo is a poor first step for
a hosted product. This builds a standard source distribution from the checked-in SDK tree
on demand, which ``pip install`` accepts directly.

A real sdist rather than a plain zip: pip treats a ``name-version/`` tarball containing
``pyproject.toml`` as a source distribution and builds it with setuptools, so the download
installs the same way a PyPI release eventually will.
"""

from __future__ import annotations

import hashlib
import io
import re
import tarfile
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.config import get_settings

# Build outputs, caches, and editor droppings have no business inside a distribution.
EXCLUDED_DIRS = frozenset(
    {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "build", "dist", ".git"}
)
EXCLUDED_SUFFIXES = (".pyc", ".pyo", ".egg-info")

# A fixed mtime keeps the archive byte-identical between builds, so the checksum shown in
# the dashboard stays stable and the browser can cache the download.
FIXED_MTIME = 315532800  # 1980-01-01, the earliest a zip/tar member can portably claim

VERSION_RE = re.compile(r'^__version__\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)


class SdkUnavailable(RuntimeError):
    """The SDK source tree is not present in this deployment."""


@dataclass(frozen=True)
class SdkArchive:
    filename: str
    version: str
    content: bytes
    sha256: str

    @property
    def size_bytes(self) -> int:
        return len(self.content)


def sdk_root() -> Path | None:
    """Locate the SDK source tree, or None if this image was built without it.

    Configurable because the layout differs between a repo checkout and the container,
    where the build copies the SDK in beside the backend.
    """
    configured = get_settings().sdk_source_dir
    candidates = [Path(configured)] if configured else []

    # Walk up from this file looking for a sibling sdk/ directory. Indexing parents
    # directly would raise IndexError in the container, where the app sits two levels
    # below the filesystem root.
    here = Path(__file__).resolve()
    candidates += [parent / "sdk" for parent in here.parents]

    for path in candidates:
        if (path / "pyproject.toml").exists() and (path / "agentguard").is_dir():
            return path
    return None


def sdk_version(root: Path) -> str:
    """Read ``__version__`` from the source rather than importing it.

    The API server does not have the SDK installed, and importing it here would drag
    ``httpx`` and the package's own import side effects into the request path.
    """
    init = root / "agentguard" / "__init__.py"
    match = VERSION_RE.search(init.read_text(encoding="utf-8"))
    return match.group(1) if match else "0.0.0"


def _distributable_files(root: Path) -> list[Path]:
    files = [
        path
        for path in root.rglob("*")
        if path.is_file()
        and not path.name.endswith(EXCLUDED_SUFFIXES)
        and not any(part in EXCLUDED_DIRS for part in path.relative_to(root).parts)
        and not any(part.endswith(".egg-info") for part in path.relative_to(root).parts)
    ]
    # Sorted so the archive is reproducible; unordered rglob would change the checksum.
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def _source_fingerprint(root: Path, files: list[Path]) -> str:
    """Cheap change detector: rebuild only when a file's size or mtime moves."""
    digest = hashlib.sha256()
    for path in files:
        stat = path.stat()
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(f"{stat.st_size}:{stat.st_mtime_ns}".encode())
    return digest.hexdigest()


def build_archive(root: Path) -> SdkArchive:
    version = sdk_version(root)
    prefix = f"agentguard-{version}"
    buffer = io.BytesIO()

    # gzip with mtime=0, otherwise the timestamp in the gzip header changes every build
    # and the checksum with it.
    with tarfile.open(fileobj=buffer, mode="w:gz", compresslevel=9, format=tarfile.PAX_FORMAT) as tar:
        for path in _distributable_files(root):
            relative = path.relative_to(root).as_posix()
            info = tar.gettarinfo(str(path), arcname=f"{prefix}/{relative}")
            info.mtime = FIXED_MTIME
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = 0o644
            with path.open("rb") as fh:
                tar.addfile(info, fh)

    # tarfile writes the current time into the gzip header; rewrite those 4 bytes so the
    # archive is byte-stable. Bytes 4-8 of a gzip stream are its MTIME field.
    content = bytearray(buffer.getvalue())
    content[4:8] = (0).to_bytes(4, "little")
    blob = bytes(content)

    return SdkArchive(
        filename=f"{prefix}.tar.gz",
        version=version,
        content=blob,
        sha256=hashlib.sha256(blob).hexdigest(),
    )


@lru_cache(maxsize=1)
def _cached(fingerprint: str, root_str: str) -> SdkArchive:
    return build_archive(Path(root_str))


def get_archive() -> SdkArchive:
    """Return the SDK archive, rebuilding only when the source tree has changed.

    Packaging takes tens of milliseconds, which is not something to repeat on every
    dashboard page load, but caching forever would serve a stale SDK to anyone editing it
    locally with the dev server running.
    """
    root = sdk_root()
    if root is None:
        raise SdkUnavailable(
            "The SDK source tree is not available in this deployment. Install from "
            "source control, or rebuild the API image with the sdk/ directory included."
        )
    files = _distributable_files(root)
    return _cached(_source_fingerprint(root, files), str(root))


def archive_metadata() -> dict[str, object]:
    archive = get_archive()
    root = sdk_root()
    return {
        "version": archive.version,
        "filename": archive.filename,
        "size_bytes": archive.size_bytes,
        "sha256": archive.sha256,
        "python_requires": _python_requires(root) if root else ">=3.10",
        "built_at": int(time.time()),
    }


def _python_requires(root: Path) -> str:
    match = re.search(
        r'^requires-python\s*=\s*["\']([^"\']+)["\']',
        (root / "pyproject.toml").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    return match.group(1) if match else ">=3.10"
