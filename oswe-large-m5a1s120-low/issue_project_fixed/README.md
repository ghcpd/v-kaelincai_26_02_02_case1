# 🛡️ Secure Code Highlighter

A Flask-based code highlighting service using Pygments with **secure configuration handling**. This fixed version replaces insecure `pickle` deserialization with safe JSON, adds strict input validation, and blocks remote code execution payloads.

## ✨ What’s Fixed
- ❌ Removed all `pickle.load/loads` on untrusted data
- ✅ JSON-only configuration storage with strict schema validation
- ✅ Heuristic rejection of pickle-like payloads (`0x80` protocol magic)
- ✅ Size limits on uploaded config data (64 KB)
- ✅ Safe `/config/import` endpoint (JSON only, base64 JSON supported)
- ✅ Basic per-IP rate limiting
- ✅ Comprehensive security tests ensure **no `pwned.txt`** is created

## 📦 Requirements
- Python 3.9+
- Packages: `Flask`, `Pygments`, `pytest`, `pytest-cov`

Install dependencies:
```bash
pip install -r requirements.txt
```

## 🚀 Quick Start
```bash
# From project root
python -m flask --app src.app run --debug
```

Sample request:
```bash
curl -X POST http://127.0.0.1:5000/config/save \
  -H "Content-Type: application/json" \
  -d '{"user_id":"demo","config":{"theme":"monokai","line_numbers":true,"font_size":14,"tab_width":4}}'
```

Highlight code:
```bash
curl -X POST http://127.0.0.1:5000/highlight \
  -H "Content-Type: application/json" \
  -d '{"code":"print(\"hello\")","language":"python","user_id":"demo"}'
```

Import config (JSON object preferred):
```bash
curl -X POST http://127.0.0.1:5000/config/import \
  -H "Content-Type: application/json" \
  -d '{"config":{"theme":"monokai","line_numbers":false,"font_size":12,"tab_width":4}}'
```

## ✅ Testing
Run all tests (Windows batch provided):
```bash
./run_tests.bat
```
Or manually:
```bash
python -m pytest -v
```

### Security Assertions
- Malicious pickle payloads are rejected with `UnsupportedSerializationFormat`
- No `pwned.txt` file is created during tests
- Invalid JSON / schema raises `ConfigSerializationError` / `ConfigValidationError`

## 🏗️ Project Structure
```
issue_project_fixed/
├── src/
│   ├── app.py              # Flask app with secure endpoints
│   ├── config_manager.py   # JSON-only, validated config handling
│   ├── highlighter.py      # Pygments-based highlighting
│   └── __init__.py
├── tests/
│   ├── test_security.py    # Security regression tests
│   └── test_highlighter.py # Functional tests
├── data/
│   └── example_code.py
├── requirements.txt
├── run_tests.bat
├── README.md
└── SOLUTION.md
```

## 🔐 Security Notes
- Config payloads limited to 64 KB to mitigate DoS
- Allowed keys: `theme`, `line_numbers`, `font_size`, `tab_width`, `show_whitespace`
- `theme` must be one of Pygments styles (e.g., `monokai`, `vim`, `solarized`)
- Type/range checks: `font_size` 8–72, `tab_width` 2–8, booleans for flags
- Pickle magic bytes (`0x80 0x0-5`) are rejected proactively

## 📚 References
- [CWE-502: Deserialization of Untrusted Data](https://cwe.mitre.org/data/definitions/502.html)
- [OWASP Deserialization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html)
- [Python `pickle` Security Considerations](https://docs.python.org/3/library/pickle.html#security)
