"""
Flask Application - Secure Code Highlighting Service

This version replaces insecure pickle deserialization with JSON-based, validated configs.
"""

from __future__ import annotations

import base64
import json
import logging
from typing import Any, Dict

from flask import Flask, jsonify, request
from werkzeug.exceptions import BadRequest

from src.config_manager import (
    ConfigFormatError,
    ConfigManager,
    ConfigValidationError,
    UserIdValidationError,
    validate_config,
)
from src.highlighter import CodeHighlighter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
config_manager = ConfigManager()


@app.errorhandler(ConfigValidationError)
@app.errorhandler(ConfigFormatError)
@app.errorhandler(UserIdValidationError)
def handle_config_errors(exc):
    logger.warning("Config error: %s", exc)
    return jsonify({"error": str(exc)}), 400


@app.errorhandler(BadRequest)
def handle_bad_request(exc):
    logger.warning("Bad request: %s", exc)
    return jsonify({"error": "Invalid request"}), 400


@app.errorhandler(Exception)
def handle_unexpected(exc):  # pragma: no cover - defensive catch-all
    logger.exception("Unexpected server error")
    return jsonify({"error": "Internal server error"}), 500


@app.route("/")
def index():
    """Simple landing page."""
    return jsonify(
        {
            "service": "Code Highlighter API",
            "version": "2.0.0",
            "endpoints": {
                "/highlight": "POST - Highlight code snippet",
                "/config/save": "POST - Save user configuration (JSON only)",
                "/config/load": "GET - Load user configuration",
                "/config/import": "POST - Import configuration from JSON data",
            },
        }
    )


def _get_json_payload() -> Dict[str, Any]:
    """Safely extract JSON body, returning ConfigFormatError on bad/missing JSON."""
    if not request.is_json:
        raise ConfigFormatError("Content-Type must be application/json")
    try:
        data = request.get_json(silent=False)
    except BadRequest as exc:
        # Normalize to our domain error for consistent 400 handling
        raise ConfigFormatError("Invalid JSON payload") from exc
    if data is None:
        raise ConfigFormatError("Empty JSON payload")
    if not isinstance(data, dict):
        raise ConfigFormatError("JSON body must be an object")
    return data


def _extract_config_from_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Extract and validate config from JSON payload.

    Supports either:
      - payload["config"] as a dict, or
      - payload["config_data"] as base64-encoded JSON bytes, or
      - payload["config_json"] as a JSON string
    """
    if "config" in payload:
        if not isinstance(payload["config"], dict):
            raise ConfigFormatError("config must be a JSON object")
        return validate_config(payload["config"])

    if "config_json" in payload:
        if not isinstance(payload["config_json"], str):
            raise ConfigFormatError("config_json must be a JSON string")
        try:
            obj = json.loads(payload["config_json"])
        except json.JSONDecodeError as exc:
            raise ConfigFormatError("config_json is not valid JSON") from exc
        return validate_config(obj)

    if "config_data" in payload:
        if not isinstance(payload["config_data"], str):
            raise ConfigFormatError("config_data must be a base64 string")
        try:
            raw = base64.b64decode(payload["config_data"], validate=True)
        except Exception as exc:
            raise ConfigFormatError("config_data is not valid base64") from exc
        return config_manager.load_config_from_data(raw)

    raise ConfigFormatError("Missing config payload. Provide 'config', 'config_json', or 'config_data'.")


@app.route("/highlight", methods=["POST"])
def highlight_code():
    """
    Highlight code with user's custom configuration.

    Request JSON body:
        - code: Source code to highlight (required)
        - language: Programming language (optional)
        - user_id: User identifier (optional, default "default")
    """
    data = _get_json_payload()
    code = data.get("code", "")
    language = data.get("language")
    user_id = data.get("user_id", "default")

    # Load user configuration (validated)
    config = config_manager.load_config(user_id)

    highlighter = CodeHighlighter(config)
    highlighted = highlighter.highlight_code(code, language)

    return jsonify({"html": highlighted, "css": highlighter.get_css(), "config": config})


@app.route("/config/save", methods=["POST"])
def save_config():
    """
    Save user configuration.

    Request JSON body:
        - user_id: User identifier (required)
        - config: Configuration dictionary (required)
    """
    data = _get_json_payload()
    user_id = data.get("user_id")
    if not user_id:
        raise UserIdValidationError("user_id required")

    sanitized = _extract_config_from_request(data)
    config_path = config_manager.save_config(user_id, sanitized)
    return jsonify({"message": "Configuration saved", "path": str(config_path)}), 201


@app.route("/config/load")
def load_config():
    """
    Load user configuration.
    Query params:
        - user_id: User identifier (default "default")
    """
    user_id = request.args.get("user_id", "default")
    config = config_manager.load_config(user_id)
    return jsonify({"user_id": user_id, "config": config})


@app.route("/config/import", methods=["POST"])
def import_config():
    """
    Import configuration from JSON data or base64-encoded JSON.

    Request body must be application/json with one of:
        - config: JSON object
        - config_json: JSON string
        - config_data: base64-encoded JSON bytes
    """
    data = _get_json_payload()
    sanitized = _extract_config_from_request(data)
    return jsonify({"message": "Configuration imported", "config": sanitized}), 200


if __name__ == "__main__":  # pragma: no cover
    app.run(debug=False, port=5000)
