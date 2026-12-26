"""Bounded temporary-file handling for untrusted uploads."""

from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO


class UploadTooLarge(Exception):
    """Raised when a streamed upload exceeds the configured byte limit."""


def stream_to_temporary_file(
    source: BinaryIO,
    directory: Path,
    maximum_bytes: int,
    chunk_size: int = 64 * 1024,
) -> tuple[Path, int]:
    """Copy an upload in bounded chunks and remove partial data on failure."""

    directory.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    total = 0

    try:
        with NamedTemporaryFile(
            mode="wb",
            dir=directory,
            prefix=".upload-",
            suffix=".tmp",
            delete=False,
        ) as target:
            temporary_path = Path(target.name)
            while True:
                block = source.read(chunk_size)
                if not block:
                    break
                total += len(block)
                if total > maximum_bytes:
                    raise UploadTooLarge
                target.write(block)
        return temporary_path, total
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
