"""DEDUPE_S3_SCHEME selects the S3 endpoint scheme and defaults to https."""

import importlib.util
from pathlib import Path

import dotenv
import pytest

CONFIG_PATH = Path(__file__).resolve().parents[1] / "utils" / "foidedupeconfig.py"
SERVICE_PATH = Path(__file__).resolve().parents[1] / "services" / "s3documentservice.py"


def load_config(monkeypatch, scheme):
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: None)
    if scheme is None:
        monkeypatch.delenv("DEDUPE_S3_SCHEME", raising=False)
    else:
        monkeypatch.setenv("DEDUPE_S3_SCHEME", scheme)
    spec = importlib.util.spec_from_file_location("foidedupeconfig_under_test", CONFIG_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "scheme, expected",
    [(None, "https"), ("", "https"), ("https", "https"), ("http", "http")],
)
def test_dedupe_s3_scheme(monkeypatch, scheme, expected):
    assert load_config(monkeypatch, scheme).dedupe_s3_scheme == expected


def test_s3documentservice_does_not_hardcode_https():
    # Building the endpoint needs a full PDF flattening run, so guard the source instead.
    source = SERVICE_PATH.read_text()

    assert "dedupe_s3_scheme" in source
    assert "https://" not in source
