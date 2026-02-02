# SOLUTION

## Problem Analysis
- **CWE-502**: Untrusted pickle deserialization allowed arbitrary code execution (RCE).
- Vulnerable functions: `load_config_from_data`, `load_config`, `import_config_file` (all used `pickle.load/loads`).
- Attackers could craft payloads with `__reduce__` to execute system commands (e.g., create `pwned.txt`).

## Solution Approach
- **Eliminate pickle** for user data; adopt **JSON** serialization.
- Implement **strict validation** with `ConfigValidationError` for schema and value checks.
- Harden Flask endpoints to accept only JSON configs and return **400** on invalid input.
- Default to safe configs on load failures to preserve functionality.

## Technical Changes
- `src/config_manager.py`
  - Added `ConfigValidationError`.
  - Replaced pickle with JSON; added `_read_json_file`, `_write_json_file` (atomic write).
  - `validate_config` enforces allowed keys, type checks, ranges, allowed themes.
  - `load_config_from_data` decodes UTF-8 JSON only; rejects pickle and random bytes.
  - `load_config` returns defaults on invalid files (logs warning).
- `src/app.py`
  - Endpoints validate input and return 400 on errors.
  - `/config/import` accepts `config` object or base64 JSON `config_data`; raw bytes parsed as JSON bytes.
- Tests
  - `tests/test_security.py`: asserts exceptions on pickle payloads, no `pwned.txt`, API rejects malicious payloads, accepts valid configs.
  - `tests/test_highlighter.py`: functional parity with legacy; cleans up test dirs.
- `run_tests.bat`: installs deps and runs pytest on Windows.

## Before / After
**Before (vulnerable)**
```python
config = pickle.loads(config_data)
```
**After (secure)**
```python
parsed = json.loads(raw)
return self.validate_config(parsed)
```

## Testing Strategy
- `pytest tests/test_security.py -v`: ensures RCE blocked, invalid inputs raise `ConfigValidationError`, no `pwned.txt` created.
- `pytest tests/test_highlighter.py -v`: verifies highlighting and config persistence.
- Windows script: `run_tests.bat`.

## Security Considerations
- No deserialization of untrusted code-capable formats.
- Input validation for schema and values; defaults applied.
- Safe file handling (UTF-8 JSON, atomic writes).
- Logging on invalid configs (without leaking sensitive data).

## Lessons Learned
- Never deserialize untrusted data with pickle (or code-executable formats).
- Validate and sanitize all user input; enforce schemas.
- Provide secure defaults and fail-safe behavior.
- Security tests must assert absence of side effects (no `pwned.txt`).
