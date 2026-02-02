"""
Flask Application - Code Highlighting Service - SECURE VERSION

This version implements proper security measures to prevent code injection attacks.
All pickle usage has been removed and replaced with safe JSON serialization.
"""

from flask import Flask, request, jsonify, render_template_string
from src.config_manager import ConfigManager
from src.highlighter import CodeHighlighter
import base64
import json

app = Flask(__name__)
config_manager = ConfigManager()


@app.route('/')
def index():
    """Simple landing page."""
    return jsonify({
        'service': 'Code Highlighter API - SECURE',
        'version': '2.0.0',
        'security': 'Pickle deserialization vulnerability FIXED',
        'endpoints': {
            '/highlight': 'POST - Highlight code snippet',
            '/config/save': 'POST - Save user configuration',
            '/config/load': 'GET - Load user configuration',
            '/config/import': 'POST - Import configuration from JSON data',
            '/health': 'GET - Health check'
        }
    })


@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'security': 'hardened',
        'serialization': 'JSON (safe)'
    })


@app.route('/highlight', methods=['POST'])
def highlight_code():
    """
    Highlight code with user's custom configuration.
    
    Request body (JSON):
        - code: Source code to highlight (required)
        - language: Programming language (optional, auto-detect if omitted)
        - user_id: User identifier (optional, default: 'default')
    
    Returns:
        JSON with highlighted HTML, CSS, and configuration
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'JSON request body required'}), 400
        
        code = data.get('code', '')
        if not code:
            return jsonify({'error': 'code field is required'}), 400
        
        language = data.get('language')
        user_id = data.get('user_id', 'default')
        
        # Limit code size to prevent DoS
        if len(code) > 100000:  # 100KB limit
            return jsonify({'error': 'Code too large (max 100KB)'}), 400
        
        # Load user configuration (safe - uses JSON)
        config = config_manager.load_config(user_id)
        
        # Highlight code
        highlighter = CodeHighlighter(config)
        highlighted = highlighter.highlight_code(code, language)
        
        return jsonify({
            'html': highlighted,
            'css': highlighter.get_css(),
            'config': config
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/config/save', methods=['POST'])
def save_config():
    """
    Save user configuration.
    
    Request body (JSON):
        - user_id: User identifier (required)
        - config: Configuration dictionary (required)
    
    Returns:
        JSON confirmation with saved config path
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'JSON request body required'}), 400
        
        user_id = data.get('user_id')
        config = data.get('config')
        
        if not user_id or not config:
            return jsonify({'error': 'user_id and config required'}), 400
        
        # Save config (safe - uses JSON, validates schema)
        config_path = config_manager.save_config(user_id, config)
        
        return jsonify({
            'message': 'Configuration saved successfully',
            'path': config_path,
            'config': config
        })
    
    except ValueError as e:
        return jsonify({'error': f'Validation error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/config/load')
def load_config():
    """
    Load user configuration.
    
    Query params:
        - user_id: User identifier (default: 'default')
    
    Returns:
        JSON with user configuration
    """
    try:
        user_id = request.args.get('user_id', 'default')
        
        # Load config (safe - uses JSON)
        config = config_manager.load_config(user_id)
        
        return jsonify({
            'user_id': user_id,
            'config': config
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/config/import', methods=['POST'])
def import_config():
    """
    Import configuration from JSON data.
    
    SECURITY FIX: This endpoint was the primary attack vector.
    Now only accepts JSON data with strict validation.
    
    Request formats:
    1. JSON with base64-encoded config:
       {"config_data": "<base64-encoded JSON>"}
    
    2. Raw JSON in request body:
       {"theme": "monokai", "line_numbers": true, ...}
    
    Returns:
        JSON confirmation with imported configuration
    """
    try:
        content_type = request.content_type
        
        if content_type and 'application/json' in content_type:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Invalid JSON'}), 400
            
            # Check if it's base64-encoded
            if 'config_data' in data:
                config_b64 = data.get('config_data')
                
                if not config_b64:
                    return jsonify({'error': 'config_data cannot be empty'}), 400
                
                try:
                    # Decode base64
                    config_bytes = base64.b64decode(config_b64)
                    
                    # Load from JSON bytes (safe - no code execution)
                    config = config_manager.load_config_from_data(config_bytes)
                
                except Exception as e:
                    return jsonify({'error': f'Invalid base64 or JSON data: {e}'}), 400
            
            else:
                # Direct JSON object
                config = config_manager._validate_config(data)
        
        else:
            # Accept raw bytes (must be JSON)
            config_bytes = request.get_data()
            
            if not config_bytes:
                return jsonify({'error': 'Empty request body'}), 400
            
            # Load from JSON bytes (safe)
            config = config_manager.load_config_from_data(config_bytes)
        
        return jsonify({
            'message': 'Configuration imported successfully',
            'config': config,
            'security_note': 'JSON deserialization is safe - no code execution possible'
        })
    
    except ValueError as e:
        return jsonify({'error': f'Validation error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': f'Import failed: {e}'}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    print("=" * 60)
    print("Code Highlighter Service - SECURE VERSION")
    print("=" * 60)
    print("Security: Pickle vulnerability FIXED")
    print("Serialization: JSON (safe)")
    print("Validation: JSON Schema enforced")
    print("=" * 60)
    app.run(debug=True, port=5000)
