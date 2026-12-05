"""The presigned URL endpoint builds its S3 endpoint from OSS_S3_HOST, which may carry a scheme."""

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
    return clients


@pytest.mark.parametrize(
    "value, expected",
    [("storage:8333", "https://storage:8333/"), ("http://storage:8334", "http://storage:8334/")],
)
def test_presigned_endpoint_uses_host_scheme(
    app, storage_record, s3clients, identity, monkeypatch, value, expected
):
    baseurl, host = foiflowmasterdata.split_s3_host(value)
    monkeypatch.setattr(foiflowmasterdata, "s3baseurl", baseurl)
    monkeypatch.setattr(foiflowmasterdata, "s3host", host)

    response = app.test_client().get(
        "/api/foiflow/oss/presigned/910001",
        headers={"Authorization": "Bearer " + identity.token()},
    )

    assert response.status_code == 200
    assert [client["endpoint_url"] for client in s3clients] == [expected]
