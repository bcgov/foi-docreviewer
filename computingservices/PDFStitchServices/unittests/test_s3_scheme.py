"""PDFSTITCH_S3_SCHEME selects the upload URL scheme, defaults to https and leaves the signed host unchanged."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import dotenv
import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def uploads(monkeypatch):
    """Load s3documentservice against the real config, without the database or Redis helpers."""

    def setup(scheme):
        monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: None)
        monkeypatch.setenv("PDFSTITCH_S3_HOST", "storage:8333")
        monkeypatch.setenv("PDFSTITCH_S3_ENV", "dev")
        if scheme is None:
            monkeypatch.delenv("PDFSTITCH_S3_SCHEME", raising=False)
        else:
            monkeypatch.setenv("PDFSTITCH_S3_SCHEME", scheme)
        utils = ModuleType("utils")
        utils.gets3credentialsobject = None
        services = ModuleType("services")
        services.__path__ = []
        services.getdbconnection = services.gets3credentialsobject = None
        monkeypatch.setitem(sys.modules, "utils", utils)
        monkeypatch.setitem(sys.modules, "services", services)
        monkeypatch.delitem(sys.modules, "config", raising=False)
        load("config", ROOT / "config.py")
        service = load("services.s3documentservice", ROOT / "services" / "s3documentservice.py")
        monkeypatch.delitem(sys.modules, "services.s3documentservice")
        monkeypatch.delitem(sys.modules, "config")

        calls = []
        signed = SimpleNamespace(request=SimpleNamespace(headers={"x-amz-date": "date", "Authorization": "auth"}))

        def put(url, **kwargs):
            calls.append((url, kwargs))
            return signed

        monkeypatch.setattr(service.requests, "put", put)
        return service, calls

    return setup


@pytest.mark.parametrize(
    "scheme, expected",
    [(None, "https"), ("", "https"), ("https", "https"), ("http", "http")],
)
def test_uploadbytes_uses_scheme_and_signs_bare_host(uploads, scheme, expected):
    service, calls = uploads(scheme)
    credentials = SimpleNamespace(s3accesskey="key", s3secretkey="secret")

    result = service.uploadbytes("file.zip", b"zip", "EDU-2026-1", "EDU", credentials)

    url = f"{expected}://storage:8333/edu-dev-e/EDU-2026-1/file.zip"
    assert result == {"success": True, "filename": "file.zip", "documentpath": url}
    assert [call[0] for call in calls] == [url, url]
    assert calls[0][1]["auth"].aws_host == "storage:8333"
