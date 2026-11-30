"""The server started by wsgi.py must not run the Werkzeug debugger in deployed environments."""

import importlib.util
import sys
import types
from pathlib import Path

import pytest

WSGI_PATH = Path(__file__).resolve().parents[2] / "wsgi.py"


@pytest.fixture
def wsgi(monkeypatch):
    """Load wsgi.py with the app factory and eventlet stubbed, so no database or network is needed."""
    fake_api = types.ModuleType("reviewer_api")
    fake_api.create_app = lambda *args, **kwargs: object()
    fake_eventlet = types.ModuleType("eventlet")
    fake_eventlet.monkey_patch = lambda *args, **kwargs: None
    monkeypatch.setitem(sys.modules, "reviewer_api", fake_api)
    monkeypatch.setitem(sys.modules, "eventlet", fake_eventlet)

    spec = importlib.util.spec_from_file_location("reviewer_wsgi_under_test", WSGI_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_debugger_and_reloader_are_off_by_default(wsgi):
    options = wsgi.run_options({})

    assert options["debug"] is False
    assert options["use_reloader"] is False
    assert options["host"] == "0.0.0.0"


@pytest.mark.parametrize("value", ["", "0", "false", "False", "no", "production"])
def test_debugger_stays_off_for_non_true_values(wsgi, value):
    options = wsgi.run_options({"FLASK_DEBUG": value})

    assert options["debug"] is False
    assert options["use_reloader"] is False


@pytest.mark.parametrize("value", ["1", "true", "TRUE", " yes "])
def test_debugger_can_be_enabled_for_local_development(wsgi, value):
    options = wsgi.run_options({"FLASK_DEBUG": value})

    assert options["debug"] is True
    assert options["use_reloader"] is True


def test_flask_env_production_alone_does_not_enable_debug(wsgi):
    assert wsgi.run_options({"FLASK_ENV": "production"})["debug"] is False
