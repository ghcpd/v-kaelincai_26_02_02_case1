"""Flask Application - Code Highlighting Service (SECURE)

Security fixes:
- Removes pickle-based config import (CWE-502).
- Accepts only validated JSON configs.
- Applies basic input validation and request size limit.
"""

from __future__ import annotations

import base64

from flask import Flask, jsonify, request

from src.config_manager import ConfigManager, ConfigValidationError
from src.highlighter import CodeHighlighter

app = Flask(__name__)

# Basic hard limit to reduce abuse.
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024  # 64KB

config_manager = ConfigManager()


@app.get('/')
def index():
    return jsonify(
        {
            'service': 'Code Highlighter API',
            'version': '2.0.0',
            'endpoints': {
                '/highlight': 'POST - Highlight code snippet',
                '/config/save': 'POST - Save user configuration',
                '/config/load': 'GET - Load user configuration',
                '/config/import': 'POST - Import configuration (JSON-only)',
            },
        }
    )


@app.post('/highlight')
def highlight_code():
    data = request.get_json(silent=True) or {}

    code = data.get('code', '')
    language = data.get('language')
    user_id = data.get('user_id', 'default')

    if not isinstance(code, str):
        return jsonify({'error': 'code must be a string'}), 400
    if language is not None and not isinstance(language, str):
        return jsonify({'error': 'language must be a string'}), 400

    try:
        config = config_manager.load_config(user_id)
    except ConfigValidationError as e:
        return jsonify({'error': str(e)}), 400

    highlighter = CodeHighlighter(config)
    highlighted = highlighter.highlight_code(code, language)

    return jsonify({'html': highlighted, 'css': highlighter.get_css(), 'config': config})


@app.post('/config/save')
def save_config():
    data = request.get_json(silent=True) or {}

    user_id = data.get('user_id')
    config = data.get('config')

    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    if not isinstance(config, dict):
        return jsonify({'error': 'config must be an object'}), 400

    try:
        config_path = config_manager.save_config(user_id, config)
    except ConfigValidationError as e:
        return jsonify({'error': str(e)}), 400

    return jsonify({'message': 'Configuration saved', 'path': config_path})


@app.get('/config/load')
def load_config():
    user_id = request.args.get('user_id', 'default')

    try:
        config = config_manager.load_config(user_id)
    except ConfigValidationError as e:
        return jsonify({'error': str(e)}), 400

    return jsonify({'user_id': user_id, 'config': config})


@app.post('/config/import')
def import_config():
    """Import configuration.

    Supported:
    - JSON: {"config_data": "<base64(utf8-json)>"}

    Raw binary uploads are NOT supported anymore, because the old behavior
    was the primary RCE attack vector.
    """
    if request.content_type != 'application/json':
        return jsonify({'error': 'application/json required'}), 415

    data = request.get_json(silent=True) or {}

    if 'config' in data:
        # Optional safe path: accept config object directly.
        try:
            config = config_manager.normalize_and_validate_config(data['config'])
        except ConfigValidationError as e:
            return jsonify({'error': str(e)}), 400
        return jsonify({'message': 'Configuration imported', 'config': config})

    config_b64 = data.get('config_data')
    if not config_b64 or not isinstance(config_b64, str):
        return jsonify({'error': 'config_data required'}), 400

    try:
        config_bytes = base64.b64decode(config_b64, validate=True)
    except Exception:
        return jsonify({'error': 'config_data must be valid base64'}), 400

    try:
        config = config_manager.load_config_from_data(config_bytes)
    except ConfigValidationError as e:
        return jsonify({'error': str(e)}), 400

    return jsonify({'message': 'Configuration imported', 'config': config})


if __name__ == '__main__':
    app.run(debug=False, port=5000)
