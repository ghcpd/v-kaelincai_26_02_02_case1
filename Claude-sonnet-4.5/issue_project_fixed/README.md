# Code Highlighter Service - SECURE VERSION

A secure code syntax highlighting web service with **FIXED** pickle deserialization vulnerability.

[![Security](https://img.shields.io/badge/security-hardened-green)](SOLUTION.md)
[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen)](tests/)

## 🔒 Security Fix Summary

**CRITICAL VULNERABILITY FIXED**: This version eliminates the insecure pickle deserialization vulnerability (CWE-502) that allowed Remote Code Execution (RCE).

### What Was Fixed
- ❌ **REMOVED**: All `pickle.load()` and `pickle.loads()` calls
- ✅ **REPLACED**: Secure JSON serialization with schema validation
- ✅ **ADDED**: Input validation and sanitization
- ✅ **ADDED**: Size limits to prevent DoS attacks
- ✅ **ADDED**: Path traversal protection

**Result**: No arbitrary code execution is possible. All security tests pass.

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Windows 11 (or any OS with Python)

### Installation

1. **Clone or extract the project**:
   ```bash
   cd C:\BugBash\workSpace4\Claude-sonnet-4.5\issue_project_fixed
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run tests to verify security**:
   ```bash
   run_tests.bat
   ```
   
   Or manually:
   ```bash
   python -m pytest tests/ -v
   ```

4. **Start the web service** (optional):
   ```bash
   python -m src.app
   ```
   
   Service runs at: `http://localhost:5000`

## ✅ Verification

### Expected Test Results

All tests should **PASS**:

```
tests/test_security.py::test_pickle_data_is_rejected PASSED
tests/test_security.py::test_only_json_data_is_accepted PASSED
tests/test_security.py::test_malformed_json_is_rejected PASSED
tests/test_security.py::test_config_file_upload_is_safe PASSED
tests/test_security.py::test_valid_json_file_upload_works PASSED
tests/test_security.py::test_schema_validation_prevents_invalid_configs PASSED
tests/test_highlighter.py::test_highlight_python_code PASSED
tests/test_highlighter.py::test_save_and_load_config PASSED
... (all tests passing)
```

### Proof of Fix

**Before Fix**: Running security tests would create `pwned.txt` file (proving RCE)  
**After Fix**: No `pwned.txt` file is created (vulnerability eliminated)

## 📖 Usage

### API Endpoints

#### 1. Highlight Code
```bash
POST /highlight
Content-Type: application/json

{
  "code": "def hello():\n    print('Hello!')",
  "language": "python",
  "user_id": "alice"
}
```

#### 2. Save Configuration
```bash
POST /config/save
Content-Type: application/json

{
  "user_id": "alice",
  "config": {
    "theme": "monokai",
    "line_numbers": true,
    "font_size": 14
  }
}
```

#### 3. Load Configuration
```bash
GET /config/load?user_id=alice
```

#### 4. Import Configuration (Secure)
```bash
POST /config/import
Content-Type: application/json

{
  "theme": "github-dark",
  "line_numbers": false,
  "font_size": 12
}
```

### Python Usage

```python
from src.config_manager import ConfigManager
from src.highlighter import CodeHighlighter

# Create config manager (uses secure JSON)
manager = ConfigManager()

# Save user configuration
config = {
    'theme': 'monokai',
    'line_numbers': True,
    'font_size': 16
}
manager.save_config('alice', config)

# Load configuration
loaded_config = manager.load_config('alice')

# Highlight code
highlighter = CodeHighlighter(loaded_config)
code = "print('Hello, World!')"
html = highlighter.highlight_code(code, 'python')
css = highlighter.get_css()

print(html)
```

## 🧪 Testing

### Run All Tests
```bash
# Windows
run_tests.bat

# Cross-platform
python -m pytest tests/ -v
```

### Run Security Tests Only
```bash
python -m pytest tests/test_security.py -v
```

### Run Functional Tests Only
```bash
python -m pytest tests/test_highlighter.py -v
```

### Run with Coverage
```bash
python -m pytest tests/ -v --cov=src --cov-report=html
```

## 🔧 Configuration Options

### Available Themes
- `monokai` (default)
- `github-dark`
- `vim`
- `emacs`
- `solarized-dark`
- `solarized-light`
- `default`
- `colorful`
- `friendly`
- `fruity`
- `manni`
- `native`
- `pastie`
- `tango`
- `dracula`
- `one-dark`
- `nord`
- `gruvbox-dark`

### Configuration Schema
```json
{
  "theme": "monokai",
  "line_numbers": true,
  "font_size": 14,
  "tab_width": 4,
  "show_whitespace": false
}
```

**Validation Rules**:
- `theme`: Must be one of the supported themes
- `line_numbers`: Boolean
- `font_size`: Integer between 8 and 72
- `tab_width`: Integer between 1 and 8
- `show_whitespace`: Boolean

## 📁 Project Structure

```
issue_project_fixed/
├── src/
│   ├── __init__.py
│   ├── app.py                    # Flask web service (secure endpoints)
│   ├── config_manager.py         # FIXED: JSON serialization only
│   └── highlighter.py            # Syntax highlighting (unchanged)
├── tests/
│   ├── __init__.py
│   ├── test_security.py          # Security tests (all passing)
│   └── test_highlighter.py       # Functional tests (all passing)
├── data/
│   └── example_code.py           # Sample code for testing
├── requirements.txt              # Python dependencies
├── run_tests.bat                 # Windows test runner
├── README.md                     # This file
└── SOLUTION.md                   # Detailed security analysis
```

## 🔐 Security Features

1. **Safe Serialization**: JSON instead of pickle
2. **Schema Validation**: All configs validated against JSON Schema
3. **Input Sanitization**: User IDs and paths sanitized
4. **Size Limits**: 10KB max for config data (DoS prevention)
5. **Path Traversal Protection**: User IDs sanitized to prevent directory traversal
6. **Type Checking**: All inputs validated before processing
7. **Error Handling**: Graceful error handling with informative messages

## 📊 Dependencies

- **Flask** (3.0.0): Web framework
- **Pygments** (2.17.2): Syntax highlighting engine
- **pytest** (7.4.3): Testing framework
- **pytest-cov** (4.1.0): Test coverage
- **jsonschema** (4.20.0): JSON Schema validation

## 🐛 Troubleshooting

### Tests Fail to Run
```bash
# Ensure dependencies are installed
pip install -r requirements.txt

# Verify Python version
python --version  # Should be 3.8+
```

### Import Errors
```bash
# Ensure you're in the project root
cd C:\BugBash\workSpace4\Claude-sonnet-4.5\issue_project_fixed

# Run tests with proper path
python -m pytest tests/ -v
```

### `pwned.txt` File Exists
If this file exists after running tests, the vulnerability is NOT fixed. This should never happen in the fixed version.

## 📚 Additional Resources

- [SOLUTION.md](SOLUTION.md) - Detailed technical analysis of the fix
- [Original Vulnerability](../issue_project/KNOWN_ISSUE.md) - Understanding the problem
- [CWE-502](https://cwe.mitre.org/data/definitions/502.html) - Deserialization of Untrusted Data
- [OWASP Deserialization](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html)

## 🤝 Support

For questions or issues:
1. Check [SOLUTION.md](SOLUTION.md) for detailed explanations
2. Review test cases in `tests/`
3. Examine the secure implementation in `src/config_manager.py`

## 📝 License

This is a security demonstration project for educational purposes.

---

**✅ Security Status**: All vulnerabilities fixed. All tests passing.
