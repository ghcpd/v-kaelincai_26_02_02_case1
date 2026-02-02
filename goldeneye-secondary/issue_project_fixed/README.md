# Code Highlighter Service (Secure Version)

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Security: Fixed](https://img.shields.io/badge/security-FIXED-brightgreen.svg)](SOLUTION.md)

## ✅ What’s Fixed

- ❌ **Removed** all `pickle.load/loads` usage for untrusted data (CWE-502)
- ✅ **Replaced** serialization with **JSON** + strict schema validation
- ✅ **Validated** all user inputs (config keys, types, ranges, user_id patterns)
- ✅ **Blocked** malicious payloads (no `pwned.txt`, no RCE)
- ✅ **Hardened** Flask endpoints (`/config/import`, `/config/save`) to JSON-only
- ✅ **Added** simple rate limiting to deserialization paths
- ✅ **Maintained** highlighting functionality intact

## 🧭 Project Structure

```
issue_project_fixed/
├── src/
│   ├── __init__.py
│   ├── app.py                # Secure Flask app
│   ├── config_manager.py     # Safe JSON config manager with validation
│   └── highlighter.py        # Pygments-based highlighter (unchanged behavior)
├── tests/
│   ├── __init__.py
│   ├── test_highlighter.py   # Functional tests (PASS)
│   └── test_security.py      # Security regression tests (PASS)
├── data/
│   └── example_code.py       # Sample code
├── requirements.txt          # Dependencies
├── run_tests.bat             # Windows test runner
├── README.md                 # This file
└── SOLUTION.md               # Detailed analysis & fix notes
```

## 🚀 Quick Start (Windows)

```batch
run_tests.bat
```

This will:
1. Install dependencies
2. Clean any prior `pwned.txt`
3. Run **all** tests (`pytest -v`)

## 🔧 Manual Setup

```powershell
python -m pip install -r requirements.txt
python -m pytest tests/test_highlighter.py -v   # functional tests
python -m pytest tests/test_security.py -v      # security regression tests
```

## 🛡️ Security Highlights

- **Format**: JSON only (UTF-8). Non-JSON bytes are rejected with `ConfigFormatError`.
- **Validation**: Enforced keys & types: `theme`, `line_numbers`, `font_size`, `tab_width`, `show_whitespace`, `schema_version`.
- **Themes**: Validated against available Pygments styles (e.g., `monokai`, `vim`, `github`, `solarized-dark`).
- **User IDs**: Strict regex `^[A-Za-z0-9_.-]{1,64}$` prevents path traversal.
- **Rate Limiting**: Simple in-process limiter protects deserialization endpoints.
- **Legacy Files**: Old `.config` files are treated as **JSON only**. Pickle content is rejected (no execution).

## 🌐 API Usage Examples

### Highlight Code
```powershell
curl -X POST http://localhost:5000/highlight ^
  -H "Content-Type: application/json" ^
  -d "{\"code\": \"print('hi')\", \"language\": \"python\", \"user_id\": \"u1\"}"
```

### Save Config
```powershell
curl -X POST http://localhost:5000/config/save ^
  -H "Content-Type: application/json" ^
  -d "{\"user_id\": \"u1\", \"config\": {\"theme\": \"monokai\", \"line_numbers\": false, \"font_size\": 12}}"
```

### Load Config
```powershell
curl "http://localhost:5000/config/load?user_id=u1"
```

### Import Config (base64 JSON)
```python
import base64, json, requests
cfg = {"theme": "vim", "line_numbers": True}
b64 = base64.b64encode(json.dumps(cfg).encode()).decode()
resp = requests.post("http://localhost:5000/config/import", json={"config_data": b64})
print(resp.json())
```

> 🔒 **Note:** `/config/import` now accepts **only** JSON (or base64-encoded JSON). Binary pickle payloads are rejected with HTTP 400.

## 🧪 Tests

- ✅ `tests/test_highlighter.py` — Pygments highlighting & config persistence
- ✅ `tests/test_security.py` — Malicious pickle payloads rejected, no `pwned.txt`, Flask endpoints hardened, rate limiting verified

Run all tests:
```powershell
python -m pytest -v
```

## 📦 Dependencies

- Flask 3.0.0
- Pygments 2.17.2
- pytest 7.4.3
- pytest-cov 4.1.0
- jsonschema 4.21.1 (optional, not required by code but available for future schema enforcement)

## 🔁 Backward Compatibility Notes

- Config files now saved as `<user_id>.json`.
- If a legacy `<user_id>.config` file exists, it is read **as JSON only**; malformed (e.g., pickle) content raises `ConfigFormatError`.
- There is **no pickle deserialization** path to eliminate RCE risk. To migrate legacy configs safely, re-save them as JSON via `/config/save`.

## 📘 Documentation

See [`SOLUTION.md`](SOLUTION.md) for a detailed root cause analysis, code diffs, and testing strategy.

## 🛑 Security Assurance

- No `pickle` usage remains for untrusted data paths.
- Malicious `__reduce__` payloads cannot execute.
- `pwned.txt` is **never** created during tests.

---
**GitHub Copilot** • Secure, validated, and tested ✅
