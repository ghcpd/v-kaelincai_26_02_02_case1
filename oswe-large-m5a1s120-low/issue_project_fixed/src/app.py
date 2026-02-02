"""
Flask Application - Secure Code Highlighting Service

Security improvements:
- Removed pickle deserialization; use JSON-only configs
- Strict config validation via ConfigManager
- /config/import accepts only JSON and rejects pickle-like payloads
- Basic in-memory rate limiting per client IP
"""

from __future__ import annotations

import base64
import binascii
import time
from functools import wraps
from typing import Callable

from flask import Flask, request, jsonify

from src.config_manager import (
    ConfigManager,
    ConfigValidationError,
    ConfigSerializationError,
    UnsupportedSerializationFormat,
)
from src.highlighter import CodeHighlighter

app = Flask(__name__)
config_manager = ConfigManager()

# ---------------------------- Rate limiting -----------------------------
_REQUEST_LOG = {}


def rate_limit(max_requests: int = 60, window_seconds: int = 60) -> Callable:
    """
    Simple in-memory rate limiter decorator keyed by client IP.
    Not production-grade but sufficient for demo/testing.
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            client_ip = request.remote_addr or "anonymous"
            now = time.time()
            window_start = now - window_seconds
            entries = _REQUEST_LOG.setdefault(client_ip, [])
            # prune old
            while entries and entries[0] < window_start:
                entries.pop(0)
            if len(entries) >= max_requests:
                return (
                    jsonify({"error": "Rate limit exceeded. Please try again later."}),
                    429,
                )
            entries.append(now)
            return func(*args, **kwargs)

        return wrapper

    return decorator


# ---------------------------- Error handlers ----------------------------
@app.errorhandler(ConfigValidationError)
@app.errorhandler(ConfigSerializationError)
@app.errorhandler(UnsupportedSerializationFormat)
def handle_config_errors(err):
    return jsonify({"error": str(err)}), 400


@app.errorhandler(415)
def handle_unsupported_media(err):
    return jsonify({"error": "Unsupported Media Type. Use application/json."}), 415


# ------------------------------- Routes --------------------------------
@app.route("/")
@rate_limit()
def index():
    """Simple landing page."""
    return jsonify(
        {
            "service": "Code Highlighter API",
            "version": "1.1.0",
            "endpoints": {
                "/highlight": "POST - Highlight code snippet",
                "/config/save": "POST - Save user configuration",
                "/config/load": "GET - Load user configuration",
                "/config/import": "POST - Import configuration from data (JSON only)",
            },
        }
    )


@app.route("/highlight", methods=["POST"])
@rate_limit()
def highlight_code():
    """
    Highlight code with user's custom configuration.

    Request body (application/json):
        - code: Source code to highlight (required)
        - language: Programming language (optional)
        - user_id: User identifier (optional, default "default")
    """
    if not request.is_json:
        return jsonify({"error": "application/json required"}), 415

    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    language = data.get("language")
    user_id = data.get("user_id", "default")

    # Load user configuration securely
    config = config_manager.load_config(user_id)

    # Highlight code
    highlighter = CodeHighlighter(config)
    highlighted = highlighter.highlight_code(code, language)

    return jsonify({"html": highlighted, "css": highlighter.get_css(), "config": config})


@app.route("/config/save", methods=["POST"])
@rate_limit()
def save_config():
    """
    Save user configuration.

    Request body (application/json):
        - user_id: User identifier (required)
        - config: Configuration dictionary (required)
    """
    if not request.is_json:
        return jsonify({"error": "application/json required"}), 415

    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    config = data.get("config")

    if not user_id or config is None:
        return jsonify({"error": "user_id and config required"}), 400

    path = config_manager.save_config(user_id, config)
    return jsonify({"message": "Configuration saved", "path": path})


@app.route("/config/load")
@rate_limit()
def load_config_route():
    """
    Load user configuration.

    Query params:
        - user_id: User identifier
    """
    user_id = request.args.get("user_id", "default")
    config = config_manager.load_config(user_id)
    return jsonify({"user_id": user_id, "config": config})


@app.route("/config/import", methods=["POST"])
@rate_limit()
def import_config():
    """
    Import configuration from uploaded data (JSON only).

    Request body (application/json):
        - config: Direct JSON object (preferred)
        OR
        - config_data: Base64-encoded JSON bytes
    """
    if not request.is_json:
        return jsonify({"error": "application/json required"}), 415

    data = request.get_json(silent=True) or {}

    # Preferred: direct JSON object
    if "config" in data and data["config"] is not None:
        config_obj = data["config"]
        validated = config_manager.validate_config(config_obj)
        return jsonify({"message": "Configuration imported", "config": validated})

    # Fallback: base64-encoded JSON bytes
    config_b64 = data.get("config_data")
    if not config_b64:
        return jsonify({"error": "Provide 'config' object or 'config_data' base64 string"}), 400

    try:
        config_bytes = base64.b64decode(config_b64, validate=True)
    except binascii.Error as err:
        return jsonify({"error": f"Invalid base64 data: {err}"}), 400

    config = config_manager.load_config_from_data(config_bytes)

    return jsonify({"message": "Configuration imported", "config": config})


if __name__ == "__main__":
    # Debug mode is fine for local testing; disable in prod
    app.run(debug=True, port=5000)
