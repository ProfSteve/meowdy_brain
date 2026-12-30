"""WSGI / CLI entrypoint for Meowdy Brain Phase 1."""

from __future__ import annotations

import os

from meowdy_brain import create_app

app = create_app()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the Meowdy Brain Phase 1 web server.")
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Interface to bind (default: 0.0.0.0).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8080")),
        help="Port to listen on (default: $PORT or 8080).",
    )
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=os.environ.get("FLASK_DEBUG") == "1")
