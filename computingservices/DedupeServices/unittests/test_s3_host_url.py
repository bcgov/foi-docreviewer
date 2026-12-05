"""DEDUPE_S3_HOST may carry a scheme; without one the base URL stays https."""

import importlib.util
from pathlib import Path

import dotenv
import pytest

CONFIG_PATH = Path(__file__).resolve().parents[1] / "utils" / "foidedupeconfig.py"
SERVICE_PATH = Path(__file__).resolve().parents[1] / "services" / "s3documentservice.py"


def load_config(monkeypatch, value):
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("DEDUPE_S3_HOST", value)
    spec = importlib.util.spec_from_file_location("foidedupeconfig_under_test", CONFIG_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "value, baseurl, host",
    [
        ("storage:8333", "https://storage:8333", "storage:8333"),
        ("https://storage:8333", "https://storage:8333", "storage:8333"),
        ("http://storage:8334", "http://storage:8334", "storage:8334"),
        ("http://storage:8334/", "http://storage:8334", "storage:8334"),
    ],
)
def test_dedupe_s3_host(monkeypatch, value, baseurl, host):
    config = load_config(monkeypatch, value)

    assert config.dedupe_s3_base_url == baseurl
    assert config.dedupe_s3_host == host


def test_s3documentservice_does_not_hardcode_https():
    # Building the endpoint needs a full PDF flattening run, so guard the source instead.
    source = SERVICE_PATH.read_text()

    assert "dedupe_s3_base_url" in source
    assert "https://" not in source
