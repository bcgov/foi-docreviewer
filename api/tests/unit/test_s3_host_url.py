"""OSS_S3_HOST may carry a scheme; without one the base URL stays https."""

import pytest

from reviewer_api.utils.s3 import split_s3_host


@pytest.mark.parametrize(
    "value, baseurl, host",
    [
        ("storage:8333", "https://storage:8333", "storage:8333"),
        ("https://storage:8333", "https://storage:8333", "storage:8333"),
        ("http://storage:8334", "http://storage:8334", "storage:8334"),
        ("http://storage:8334/", "http://storage:8334", "storage:8334"),
        (None, "https://None", None),
    ],
)
def test_split_s3_host(value, baseurl, host):
    assert split_s3_host(value) == (baseurl, host)
