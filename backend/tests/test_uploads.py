from io import BytesIO

import pytest

from app.uploads import UploadTooLarge, stream_to_temporary_file


def test_streamed_upload_stays_within_limit(tmp_path):
    path, size = stream_to_temporary_file(BytesIO(b'valid-pdf'), tmp_path, 32)
    assert size == 9
    assert path.read_bytes() == b'valid-pdf'


def test_oversized_stream_removes_partial_temporary_file(tmp_path):
    with pytest.raises(UploadTooLarge):
        stream_to_temporary_file(BytesIO(b'x' * 33), tmp_path, 32, chunk_size=8)
    assert list(tmp_path.iterdir()) == []
