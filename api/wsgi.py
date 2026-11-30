import eventlet
#Monkey patch to allow for async actions (aka multiple workers)
eventlet.monkey_patch()


import os
from reviewer_api import create_app

_TRUE_VALUES = ("1", "true", "yes")


def run_options(environ=os.environ):
    """Options for the built-in server.

    The Werkzeug debugger and reloader stay off unless FLASK_DEBUG is set to a true
    value. In deployed environments the debugger exposes an interactive console, and
    the reloader runs a second Python process that doubles the memory footprint.
    """
    debug = environ.get("FLASK_DEBUG", "").strip().lower() in _TRUE_VALUES
    return {"host": "0.0.0.0", "debug": debug, "use_reloader": debug}


APP = create_app()
if __name__ == "__main__":
    APP.run(**run_options())
