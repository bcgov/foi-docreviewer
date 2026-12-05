"""S3 base URLs use OSS_S3_SCHEME and default to https."""

import pytest

from reviewer_api.utils.s3 import s3_base_url


@pytest.mark.parametrize(
    "scheme, expected",
    [(None, "https"), ("", "https"), ("https", "https"), ("http", "http")],
)
def test_s3_base_url(monkeypatch, scheme, expected):
    if scheme is None:
        monkeypatch.delenv("OSS_S3_SCHEME", raising=False)
    else:
        monkeypatch.setenv("OSS_S3_SCHEME", scheme)

    assert s3_base_url("storage:8333") == f"{expected}://storage:8333"
