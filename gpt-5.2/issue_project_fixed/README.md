# issue_project_fixed (Secure Version)

A small Flask service that syntax-highlights code (Pygments) and stores user configuration.

## Security Fix Summary

This project fixes **CWE-502: Deserialization of Untrusted Data** by removing all use of Python `pickle` for user-provided configuration data.

Key changes:
- Configs are stored and imported as **UTF-8 JSON** only.
- Strict **schema validation** (types, allowed keys, value ranges).
- `/config/import` no longer accepts raw binary uploads; it only accepts JSON requests.

## Setup

```bash
pip install -r requirements.txt
```

## Run (dev)

```bash
python -m src.app
```

API runs on `http://127.0.0.1:5000`.

## Test

Windows:

```bat
run_tests.bat
```

Or directly:

```bash
pytest -v
```

## API Usage

### Highlight

`POST /highlight`

```json
{
  "code": "print('hi')",
  "language": "python",
  "user_id": "default"
}
```

### Save config

`POST /config/save`

```json
{
  "user_id": "alice",
  "config": {
    "theme": "monokai",
    "line_numbers": true,
    "font_size": 14,
    "tab_width": 4,
    "show_whitespace": false
  }
}
```

### Import config (base64 JSON)

`POST /config/import`

```json
{
  "config_data": "<base64(utf8-json)>"
}
```
