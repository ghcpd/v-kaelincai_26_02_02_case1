# Secure Code Highlighter

A secure version of the code highlighting service that removes the insecure `pickle`
usage and validates user configurations using JSON.

## 🔒 Security Fix Summary
- Replaced **pickle** with **JSON** for config serialization/deserialization
- Added strict config validation (`ConfigValidationError` on bad input)
- Hardened Flask endpoints to reject malicious payloads
- Tests ensure no `pwned.txt` is ever created (no RCE)

## 🚀 Quick Start
```bash
pip install -r requirements.txt
python -m pytest -v
```

Run the service:
```bash
python -m src.app
```

## 📦 Endpoints
- `POST /highlight` — Highlight code with user config
- `POST /config/save` — Save user config (`{"user_id": "alice", "config": {...}}`)
- `GET /config/load?user_id=alice` — Load user config
- `POST /config/import` — Import config via JSON (`config` object) or base64 JSON (`config_data`)

## 🧪 Testing
- `python -m pytest tests/test_security.py -v`
- `python -m pytest tests/test_highlighter.py -v`
- Windows: `run_tests.bat`

## 🛡️ Validation Rules
- Allowed keys: `theme`, `line_numbers`, `font_size`, `tab_width`, `show_whitespace`
- Themes: `monokai`, `github`, `vim`, `solarized-dark`, `solarized-light`, `friendly`, `colorful`
- `font_size`: int 6–72
- `tab_width`: int 2–8
- Booleans for `line_numbers`, `show_whitespace`

## 📚 Dependencies
- Flask
- Pygments
- pytest, pytest-cov

## 📁 Project Structure
```
issue_project_fixed/
  src/
    app.py
    config_manager.py
    highlighter.py
  tests/
    test_security.py
    test_highlighter.py
  data/
    example_code.py
  requirements.txt
  run_tests.bat
  README.md
  SOLUTION.md
```

## ✅ Verification Checklist
- All tests pass
- No `pickle` usage for untrusted data
- No `pwned.txt` creation during tests
- Config save/load works with JSON
- Input validated and defaults applied

## ✨ Usage Example
```python
from src.config_manager import ConfigManager
cm = ConfigManager()
config = cm.validate_config({'theme': 'github', 'font_size': 12})
cm.save_config('user1', config)
print(cm.load_config('user1'))
```
