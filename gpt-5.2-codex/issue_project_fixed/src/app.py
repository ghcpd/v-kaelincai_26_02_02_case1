"""Flask application for secure code highlighting."""

from __future__ import annotations

import base64
from http import HTTPStatus
from typing import Any, Dict

from flask import Flask, jsonify, request

from .config_manager import ConfigManager, ConfigValidationError
from .highlighter import Highlighter


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.update(
        MAX_CONFIG_BYTES=10_000,
        MAX_CODE_BYTES=100_000,
    )

    config_manager = ConfigManager()
    highlighter = Highlighter()

    def _get_config_from_request(payload: Dict[str, Any]) -> Dict[str, Any]:
        config = payload.get("config", {})
        return config_manager.validate_config(config)

    @app.get("/health")
    def health() -> Any:
        return jsonify({"status": "ok"}), HTTPStatus.OK

    @app.post("/api/highlight")
    def highlight_code() -> Any:
        if not request.is_json:
            return jsonify({"error": "Expected JSON body."}), HTTPStatus.BAD_REQUEST

        payload = request.get_json(silent=True) or {}
        code = payload.get("code", "")
        language = payload.get("language", "python")

        if not isinstance(code, str) or not code:
            return jsonify({"error": "Code must be a non-empty string."}), HTTPStatus.BAD_REQUEST

        if len(code.encode("utf-8")) > app.config["MAX_CODE_BYTES"]:
            return jsonify({"error": "Code payload too large."}), HTTPStatus.REQUEST_ENTITY_TOO_LARGE

        try:
            config = _get_config_from_request(payload)
            highlighted = highlighter.highlight_code(code, language, config)
        except (ConfigValidationError, ValueError) as exc:
            return jsonify({"error": str(exc)}), HTTPStatus.BAD_REQUEST

        return jsonify({"highlighted": highlighted}), HTTPStatus.OK

    @app.post("/api/config/load")
    def load_config() -> Any:
        raw = request.get_data(cache=False) or b""
        if raw:
            if len(raw) > app.config["MAX_CONFIG_BYTES"]:
                return jsonify({"error": "Config payload too large."}), HTTPStatus.REQUEST_ENTITY_TOO_LARGE
            try:
                config = config_manager.load_config_from_data(raw)
            except ConfigValidationError as exc:
                return jsonify({"error": str(exc)}), HTTPStatus.BAD_REQUEST
            return jsonify({"config": config}), HTTPStatus.OK

        if request.is_json:
            payload = request.get_json(silent=True) or {}
            try:
                config = _get_config_from_request(payload)
            except ConfigValidationError as exc:
                return jsonify({"error": str(exc)}), HTTPStatus.BAD_REQUEST
            return jsonify({"config": config}), HTTPStatus.OK

        return jsonify({"error": "Missing config payload."}), HTTPStatus.BAD_REQUEST

    @app.post("/api/config/save")
    def save_config() -> Any:
        if not request.is_json:
            return jsonify({"error": "Expected JSON body."}), HTTPStatus.BAD_REQUEST

        payload = request.get_json(silent=True) or {}
        try:
            config = _get_config_from_request(payload)
            data = config_manager.save_config_to_data(config)
        except ConfigValidationError as exc:
            return jsonify({"error": str(exc)}), HTTPStatus.BAD_REQUEST

        encoded = base64.b64encode(data).decode("ascii")
        return jsonify({"config_data": encoded}), HTTPStatus.OK

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
