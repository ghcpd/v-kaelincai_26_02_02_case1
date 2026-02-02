"""
Flask Application - Code Highlighting Service

WARNING: This application contains deliberate security vulnerabilities for testing.
DO NOT deploy to production.
"""

from flask import Flask, request, jsonify, render_template_string
from src.config_manager import ConfigManager
from src.highlighter import CodeHighlighter
import base64

app = Flask(__name__)
config_manager = ConfigManager()


@app.route('/')
def index():
    """Simple landing page."""
    return jsonify({
        'service': 'Code Highlighter API',
        'version': '1.0.0',
        'endpoints': {
            '/highlight': 'POST - Highlight code snippet',
            '/config/save': 'POST - Save user configuration',
            '/config/load': 'GET - Load user configuration',
            '/config/import': 'POST - Import configuration from data'
        }
    })


@app.route('/highlight', methods=['POST'])
def highlight_code():
    """
    Highlight code with user's custom configuration.
    
    Request body:
        - code: Source code to highlight
        - language: Programming language (optional)
        - user_id: User identifier (optional)
    """
    data = request.get_json()
    code = data.get('code', '')
    language = data.get('language')
    user_id = data.get('user_id', 'default')
    
    # Load user configuration
    config = config_manager.load_config(user_id)
    
    # Highlight code
    highlighter = CodeHighlighter(config)
    highlighted = highlighter.highlight_code(code, language)
    
    return jsonify({
        'html': highlighted,
        'css': highlighter.get_css(),
        'config': config
    })


@app.route('/config/save', methods=['POST'])
def save_config():
    """
    Save user configuration.
    
    Request body:
        - user_id: User identifier
        - config: Configuration dictionary
    """
    data = request.get_json()
    user_id = data.get('user_id')
    config = data.get('config')
    
    if not user_id or not config:
        return jsonify({'error': 'user_id and config required'}), 400
    
    config_path = config_manager.save_config(user_id, config)
    return jsonify({
        'message': 'Configuration saved',
        'path': config_path
    })


@app.route('/config/load')
def load_config():
    """
    Load user configuration.
    
    Query params:
        - user_id: User identifier
    """
    user_id = request.args.get('user_id', 'default')
    config = config_manager.load_config(user_id)
    
    return jsonify({
        'user_id': user_id,
        'config': config
    })


@app.route('/config/import', methods=['POST'])
def import_config():
    """
    Import configuration from uploaded data or base64 string.
    
    VULNERABLE ENDPOINT: Accepts arbitrary pickle data.
    
    Request body:
        - config_data: Base64-encoded configuration data
        OR
        - raw binary data in request body
    """
    content_type = request.content_type
    
    if content_type == 'application/json':
        data = request.get_json()
        config_b64 = data.get('config_data')
        if not config_b64:
            return jsonify({'error': 'config_data required'}), 400
        config_bytes = base64.b64decode(config_b64)
    else:
        # Accept raw binary data
        config_bytes = request.get_data()
    
    # VULNERABLE: Deserializing untrusted data
    config = config_manager.load_config_from_data(config_bytes)
    
    return jsonify({
        'message': 'Configuration imported',
        'config': config
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
