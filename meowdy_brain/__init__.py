"""Meowdy Brain Phase 1 local-first PIM web application."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flask import Flask

from .db import init_db
from .routes import api_bp, close_db, web_bp

REPO_ROOT = Path(__file__).resolve().parent.parent


def _parse_bool(value: str | bool | None, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(
        __name__,
        template_folder=str(REPO_ROOT / "templates"),
        static_folder=str(REPO_ROOT / "static"),
    )

    preview_mode = _parse_bool(os.environ.get("MEOWDY_CLOUD_PREVIEW"), default=False)
    auto_seed = _parse_bool(os.environ.get("MEOWDY_AUTO_SEED"), default=preview_mode)
    default_db = "/tmp/meowdybrain.db" if preview_mode else str(REPO_ROOT / "data" / "meowdybrain.db")

    app.config.from_mapping(
        DB_PATH=os.environ.get("MEOWDY_DB_PATH", default_db),
        PREVIEW_MODE=preview_mode,
        AUTO_SEED=auto_seed,
        REPO_ROOT=str(REPO_ROOT),
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    init_db(app.config["DB_PATH"], auto_seed=bool(app.config["AUTO_SEED"]))

    app.teardown_appcontext(close_db)
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    return app
