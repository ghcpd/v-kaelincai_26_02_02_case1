# SOLUTION.md — Insecure Pickle Deserialization Fix (CWE-502)

## 🔍 Problem Analysis

- **Root Cause**: `pickle.load()` / `pickle.loads()` were used on **untrusted user data** (`load_config_from_data`, `import_config_file`, `load_config`). Pickle can execute arbitrary code via `__reduce__`, enabling **Remote Code Execution (RCE)**.
- **Attack Surface**:
  - API endpoint `POST /config/import` accepted base64 pickle blobs
  - Uploaded `.config` files were deserialized with `pickle.load`
  - Stored configs (`<user>.config`) could be poisoned and later executed
- **Why Exploitable**: No input validation; pickle allows arbitrary object graph reconstruction and function calls. Tests demonstrated creation of `pwned.txt` via `os.system` during deserialization.

## 🛠️ Solution Approach

1. **Eliminate pickle for untrusted data** — replaced with **UTF-8 JSON** serialization exclusively.
2. **Strict validation** — enforced schema (keys/types/ranges), allowed themes, and safe user IDs to prevent path traversal.
3. **Hardened endpoints** — `/config/import` now **JSON-only**; raw binary rejected.
4. **Rate limiting** — simple in-process limiter to reduce abuse of deserialization endpoints.
5. **Legacy handling** — legacy `.config` files are treated as JSON; malformed (pickle) content raises `ConfigFormatError` (no execution).
6. **Documentation & tests** — security regression tests added to ensure no RCE and no `pwned.txt` creation.

## 🔧 Technical Changes

### Before (Vulnerable)
```python
# src/config_manager.py
with open(config_path, 'rb') as f:
    config = pickle.load(f)

config = pickle.loads(config_data)  # direct user data
```

### After (Secure)
```python
# src/config_manager.py
from pygments.styles import get_all_styles

DEFAULT_CONFIG = {"theme": "monokai", "line_numbers": True, ...}

def validate_config(config: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(config, dict):
        raise ConfigValidationError("Config must be a JSON object")
    if unknown_keys:
        raise ConfigValidationError(...)
    sanitized = DEFAULT_CONFIG.copy()
    sanitized["theme"] = _validate_theme(config.get("theme", sanitized["theme"]))
    ...
    return sanitized

class ConfigManager:
    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        self.rate_limiter.check()
        text = config_data.decode("utf-8")
        data = json.loads(text)
        return validate_config(data)

    def import_config_file(self, file_path):
        data_bytes = Path(file_path).read_bytes()
        return self.load_config_from_data(data_bytes)
```

### Flask Endpoint Hardening

- **Before**: Accepted raw binary or base64 pickle; deserialized directly.
- **After**: Accepts only JSON payloads (`config`, `config_json`, or base64-encoded JSON). Errors return HTTP 400 with safe messages.

```python
@app.route('/config/import', methods=['POST'])
def import_config():
    data = request.get_json(force=True)
    sanitized = _extract_config_from_request(data)  # JSON-only
    return jsonify({"message": "Configuration imported", "config": sanitized}), 200
```

### Validation & Safety Checks

- **Themes**: Validated against `pygments.styles.get_all_styles()`
- **Booleans/ints**: Type-checked; `font_size` range 8–72, `tab_width` 2–8
- **User ID**: `^[A-Za-z0-9_.-]{1,64}$` to prevent directory traversal
- **Rate Limiting**: `RateLimiter(max_calls=60, period_seconds=60)` used on deserialization paths

## ✅ Testing Strategy & Results

- **Security Tests (`tests/test_security.py`)**
  - `test_pickle_deserialization_is_rejected`: malicious pickle raises `ConfigFormatError`, no `pwned.txt`
  - `test_config_file_upload_rejects_pickle`: uploaded pickle file rejected
  - `test_api_endpoint_rejects_pickle_payload`: Flask endpoint returns 400
  - `test_attacker_cannot_read_environment_variables`: no leakage
  - `test_input_validation_on_deserialization`: arbitrary bytes rejected
  - `test_rate_limiting_protects_from_abuse`: limiter enforced

- **Functional Tests (`tests/test_highlighter.py`)**
  - Highlighting works (with/without line numbers)
  - Default config returned for new users
  - Save/load persists across instances
  - Invalid user IDs & unknown keys rejected

- **Execution**: `python -m pytest -v` — **all tests pass**; **no `pwned.txt` created**

## 🔐 Security Considerations

- **No pickle anywhere** in untrusted paths. Legacy `.config` files are parsed as JSON only; malformed content is rejected, not executed.
- **Defense in depth**: input validation, rate limiting, user-id sanitization, and explicit error handling.
- **Principle of Least Privilege**: Config files stored under dedicated directory; user IDs constrained to prevent path traversal.
- **Logging**: Validation errors logged for monitoring.

## 🔁 Backward Compatibility

- Config files now saved as `<user_id>.json`.
- Legacy `<user_id>.config` is attempted as JSON **only**; pickle content is **not** deserialized (avoids RCE). Users should re-save configs via `/config/save`.
- Highlighting behavior unchanged.

## 📈 Before / After Summary

| Aspect                     | Before (Vulnerable)                           | After (Secure)                                        |
|---------------------------|-----------------------------------------------|-------------------------------------------------------|
| Serialization             | `pickle.load/loads` on untrusted data         | JSON only (UTF-8), strict validation                  |
| Input Validation          | None                                          | Keys/types/ranges enforced; unknown keys rejected     |
| User ID Handling          | Raw concatenation to paths                     | Regex-validated (`^[A-Za-z0-9_.-]{1,64}$`)            |
| `/config/import`          | Accepts binary/base64 pickle, executes        | JSON-only; malformed payloads -> HTTP 400             |
| Legacy Files              | `.config` pickles executed on load            | Treated as JSON; pickle content rejected              |
| Rate Limiting             | None                                          | Simple in-process limiter on deserialization paths    |
| Proof-of-Exploit (`pwned.txt`) | Created during tests                        | Not created; tests assert absence                     |

## 🧪 How to Verify

```powershell
python -m pip install -r requirements.txt
python -m pytest -v
# Ensure no pwned.txt
if (Test-Path pwned.txt) { throw 'Exploit file found!' }
```

## 📚 Lessons Learned

- **Never unpickle untrusted data**. Pickle is not a data format; it’s executable instructions.
- **Validate early**: enforce schemas and types at boundaries (API/file import).
- **Prefer safe formats**: JSON/TOML/YAML `safe_load` over pickle for configs.
- **Guard file paths**: sanitize identifiers to avoid traversal.
- **Add regression tests**: Security tests should fail loudly on reintroduction of unsafe deserialization.

---
**GitHub Copilot** — Goldeneye Secondary Internal (Internal Only) (Preview)
