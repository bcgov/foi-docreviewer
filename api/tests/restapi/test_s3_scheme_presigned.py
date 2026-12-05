"""The presigned URL endpoint builds its S3 endpoint from OSS_S3_SCHEME."""

import json

import pytest

from reviewer_api.resources import foiflowmasterdata
from reviewer_api.resources.foiflowmasterdata import documentservice, redactionservice


@pytest.fixture
def storage_record(monkeypatch):
    monkeypatch.setattr(
        documentservice,
        "getdocument",
        lambda self, id: {"filepath": "https://storage/mapper/test.pdf"},
    )
    monkeypatch.setattr(
        redactionservice,
        "getdocumentmapper",
        lambda self, key: {
            "bucket": "records",
            "attributes": json.dumps(
                {"s3accesskey": "synthetic", "s3secretkey": "synthetic-secret"}
            ),
        },
    )


@pytest.fixture
def s3clients(monkeypatch):
    clients = []

    class Client:
        def generate_presigned_url(self, **kwargs):
            return "signed"

    def client(*args, **kwargs):
        clients.append(kwargs)
        return Client()

    monkeypatch.setattr(foiflowmasterdata.boto3, "client", client)
    monkeypatch.setattr(foiflowmasterdata, "s3host", "storage:8333")
    return clients


@pytest.mark.parametrize(
    "scheme, expected",
    [(None, "https://storage:8333/"), ("http", "http://storage:8333/")],
)
def test_presigned_endpoint_uses_scheme(
    app, storage_record, s3clients, identity, monkeypatch, scheme, expected
):
    if scheme is None:
        monkeypatch.delenv("OSS_S3_SCHEME", raising=False)
    else:
        monkeypatch.setenv("OSS_S3_SCHEME", scheme)

    response = app.test_client().get(
        "/api/foiflow/oss/presigned/910001",
        headers={"Authorization": "Bearer " + identity.token()},
    )

    assert response.status_code == 200
    assert [client["endpoint_url"] for client in s3clients] == [expected]
