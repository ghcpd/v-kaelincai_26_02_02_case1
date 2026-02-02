"""
Flask Application - Secure Code Highlighting Service

- Uses JSON for configurations (no pickle)
- Validates all user-provided config data
- Rejects malicious payloads
"""
from flask import Flask, request, jsonify
from src.config_manager import ConfigManager, ConfigValidationError
from src.highlighter import CodeHighlighter
import base64

app = Flask(__name__)
config_manager = ConfigManager()


@app.route('/')
def index():
    """Simple landing page."""
    return jsonify({
        'service': 'Code Highlighter API',
        'version': '1.1.0-secure',
        'endpoints': {
            '/highlight': 'POST - Highlight code snippet',
            '/config/save': 'POST - Save user configuration',
            '/config/load': 'GET - Load user configuration',
            '/config/import': 'POST - Import configuration from data (JSON only)'
        }
    })


@app.route('/highlight', methods=['POST'])
def highlight_code():
    """Highlight code with user's custom configuration."""
    data = request.get_json(silent=True) or {}
    code = data.get('code', '')
    language = data.get('language')
    user_id = data.get('user_id', 'default')

    # Load user configuration safely (defaults on failure)
    config = config_manager.load_config(user_id)

    highlighter = CodeHighlighter(config)
    highlighted = highlighter.highlight_code(code, language)

    return jsonify({
        'html': highlighted,
        'css': highlighter.get_css(),
        'config': config
    })


@app.route('/config/save', methods=['POST'])
def save_config():
    data = request.get_json(silent=True) or {}
    user_id = data.get('user_id')
    config = data.get('config')

    if not user_id or config is None:
        return jsonify({'error': 'user_id and config required'}), 400

    try:
        config_path = config_manager.save_config(user_id, config)
    except ConfigValidationError as exc:
        return jsonify({'error': str(exc)}), 400

    return jsonify({'message': 'Configuration saved', 'path': config_path})


@app.route('/config/load')
def load_config():
    user_id = request.args.get('user_id', 'default')
    config = config_manager.load_config(user_id)
    return jsonify({'user_id': user_id, 'config': config})


@app.route('/config/import', methods=['POST'])
def import_config():
    """
    Import configuration from uploaded data or base64 string.
    Accepts only JSON payloads with either:
    - config: object
    - config_data: base64-encoded JSON bytes
    """
    data = request.get_json(silent=True)
    if data is None:
        # Attempt raw body as bytes interpreted as UTF-8 JSON
        raw_bytes = request.get_data()
        try:
            config = config_manager.load_config_from_data(raw_bytes)
            return jsonify({'message': 'Configuration imported', 'config': config})
        except ConfigValidationError as exc:
            return jsonify({'error': str(exc)}), 400

    if 'config' in data:
        try:
            config = config_manager.validate_config(data['config'])
            return jsonify({'message': 'Configuration imported', 'config': config})
        except ConfigValidationError as exc:
            return jsonify({'error': str(exc)}), 400

    if 'config_data' in data:
        config_b64 = data.get('config_data')
        if not isinstance(config_b64, str):
            return jsonify({'error': 'config_data must be a base64 string'}), 400
        try:
            config_bytes = base64.b64decode(config_b64)
            config = config_manager.load_config_from_data(config_bytes)
            return jsonify({'message': 'Configuration imported', 'config': config})
        except (ValueError, ConfigValidationError) as exc:
            return jsonify({'error': str(exc)}), 400

    # If payload looks like a config object itself, validate it directly
    try:
        config = config_manager.validate_config(data)
        return jsonify({'message': 'Configuration imported', 'config': config})
    except ConfigValidationError as exc:
        return jsonify({'error': 'config or config_data required'}), 400


if __name__ == '__main__':
    app.run(debug=True, port=5000)
