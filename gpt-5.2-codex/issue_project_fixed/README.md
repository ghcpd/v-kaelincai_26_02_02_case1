# Secure Code Highlighting Service (Fixed)

## Overview
This project provides a Flask-based code highlighting service built on Pygments. It fixes a critical deserialization vulnerability by replacing unsafe pickle usage with validated JSON handling.

## Security Fix Summary
- Removed unsafe pickle deserialization for user input.
- Added JSON-only config handling with schema validation.
- Implemented input size limits and explicit error handling.

## Installation
```bash
pip install -r requirements.txt
```

## Quick Start
```bash
python -m src.app
```

### Highlight Example
```bash
curl -X POST http://127.0.0.1:5000/api/highlight \
  -H "Content-Type: application/json" \
  -d '{"code":"print(123)","language":"python","config":{"theme":"default","language":"python","line_numbers":true,"style":"default"}}'
```

## Configuration
Configuration is JSON-only and validated against a strict schema. Supported keys:
- `theme` (string)
- `language` (string)
- `line_numbers` (boolean)
- `style` (string)

## Testing
```bash
python -m pytest -v
```

On Windows you can run:
```bash
run_tests.bat
```

## Dependencies
- Flask
- Pygments
- jsonschema
- pytest
