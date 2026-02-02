# Solution: Fixing Insecure Pickle Deserialization (CWE-502)

## Problem Analysis

### What made it unsafe

Python `pickle` is not a data format; it is a bytecode-like serialization mechanism that can invoke arbitrary callables during deserialization (e.g., via `__reduce__`). When untrusted bytes are passed to `pickle.loads()` / `pickle.load()`, an attacker can achieve **remote code execution (RCE)**.

### Where it occurred

In the vulnerable version, `pickle` was used in:
- `ConfigManager.load_config_from_data()` (directly deserializing user-provided bytes)
- `ConfigManager.import_config_file()` (loading user-uploaded files)
- `ConfigManager.load_config()` (loading stored `.config` files with pickle)

The Flask endpoint `/config/import` accepted arbitrary bytes or base64, feeding directly into `load_config_from_data`.

### Why it was exploitable

Attackers can craft a payload whose deserialization runs commands:
- Create a class with a malicious `__reduce__`
- `pickle.dumps()` it
- Send those bytes to the service
- Code executes on the server during deserialization

## Solution Approach

### Core fix

- **Removed all `pickle` usage** for configuration.
- Replaced serialization/deserialization with **UTF-8 JSON**.
- Added strict validation to ensure config is a JSON object with only allowed keys and safe values.

### Additional protections

- `user_id` is validated to prevent path traversal and unexpected filenames.
- Flask app sets a request size limit (`MAX_CONTENT_LENGTH = 64KB`).
- `/config/import` requires `application/json` and rejects raw binary uploads.

## Technical Details

### Config schema

Supported keys:
- `theme`: one of `monokai`, `github`, `vim`, `solarized-dark`, `solarized-light`
- `line_numbers`: bool
- `font_size`: int (8..72)
- `tab_width`: int (1..16)
- `show_whitespace`: bool

Unknown keys and invalid types/values are rejected with `ConfigValidationError`.

### Files changed/added

- `src/config_manager.py`: new JSON-based config manager and validation.
- `src/app.py`: updated endpoints to validate inputs and reject unsafe imports.
- `tests/test_security.py`: verifies pickle payloads are rejected and no `pwned.txt` is created.
- `tests/test_highlighter.py`: ensures highlighting and config persistence still work.

## Testing Strategy

- Unit tests ensure config validation blocks pickle and invalid JSON.
- Integration tests use Flask’s test client to ensure `/config/import` rejects base64-encoded pickle.
- Tests explicitly assert that `pwned.txt` is not created.

## Lessons Learned

- Never deserialize untrusted data with `pickle`.
- Prefer data-only formats (JSON) with schema validation.
- Treat uploads and API request bodies as hostile by default.
