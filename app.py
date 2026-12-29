"""WSGI / CLI entrypoint for Meowdy Brain Phase 1."""

from __future__ import annotations

import os

from meowdy_brain import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
