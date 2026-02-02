# 🧩 SOLUTION: Insecure Pickle Deserialization (CWE-502)

## 1) Problem Analysis
- **Root cause**: `pickle.load/loads` used on **untrusted** client-supplied data (`load_config_from_data`, `import_config_file`, `load_config`). `pickle` can execute arbitrary code via `__reduce__`, `__setstate__`, etc., enabling RCE.
- **Attack surface**:
  - `/config/import` endpoint accepted arbitrary bytes, optionally base64, and directly unpickled them.
  - Uploaded `.config` files were unpickled without validation.
  - Stored configs could be poisoned, leading to RCE on subsequent loads.
- **Impact**: Remote code execution, file system modification (`pwned.txt` proof), potential env var exfiltration, lateral movement. Confirmed by failing security tests.

## 2) Solution Approach
- **Serialization change**: Replace pickle with **JSON-only** serialization for user configs.
- **Validation**: Enforce strict schema (allowed keys, types, ranges, allowed themes via Pygments styles) before persistence or use.
- **Format detection**: Reject inputs that resemble pickle protocol (`0x80` magic + protocol byte 0–5) to proactively block typical pickle payloads.
- **Size limits**: Cap config payloads at 64 KB to mitigate DoS via oversized uploads.
- **API hardening**: `/config/import` now requires `application/json` with either a direct `config` object or base64-encoded **JSON**. Raw binary pickle is not accepted.
- **Rate limiting**: Simple per-IP in-memory limiter to reduce brute-force / flood attempts (demonstrative; not production-grade).
- **Error handling**: Dedicated exceptions (`ConfigValidationError`, `ConfigSerializationError`, `UnsupportedSerializationFormat`) mapped to HTTP 400 responses.

## 3) Key Code Changes

### Before (vulnerable)
```python
# src/config_manager.py
config = pickle.loads(config_data)  # RCE vector
```

### After (secure)
```python
# src/config_manager.py
config = self._deserialize_json_bytes(config_data)  # JSON only
return self._validate_and_normalize(config)
```

**Pickle detection heuristic**:
```python
return len(raw) >= 2 and raw[0] == 0x80 and raw[1] in {0,1,2,3,4,5}
```

**Validation rules**:
- Allowed keys: `theme`, `line_numbers`, `font_size`, `tab_width`, `show_whitespace`
- Theme must be in `pygments.styles.get_all_styles()` (plus default `monokai`)
- Types: booleans for flags, integers for sizes
- Ranges: `font_size` 8–72, `tab_width` 2–8

### App endpoint hardening
- Enforce `application/json`
- Prefer direct JSON object; fallback base64 JSON only
- Map validation/serialization errors to 400
- Reject pickle payloads

## 4) Files Modified/Added
- `src/config_manager.py` ✅ Rewritten to JSON-only + validation, pickle detection, size limits
- `src/app.py` ✅ Hardened endpoints, rate limiting, error handling, JSON-only import
- `src/highlighter.py` ✅ Unchanged core functionality (copied)
- `tests/test_security.py` ✅ Updated to assert rejection of pickle payloads and absence of `pwned.txt`; added Flask endpoint test
- `tests/test_highlighter.py` ✅ Updated for JSON persistence, added validation tests
- `run_tests.bat` ✅ Windows-friendly installer + test runner
- `README.md` ✅ Usage, security notes, testing
- `SOLUTION.md` ✅ This document

## 5) Testing Strategy & Results
- **Security tests** (`tests/test_security.py`):
  - `UnsupportedSerializationFormat` raised for pickle payloads
  - No `pwned.txt` file created (RCE blocked)
  - Invalid JSON / schema / oversized payloads rejected
  - Flask `/config/import` rejects malicious base64 pickle
- **Functional tests** (`tests/test_highlighter.py`):
  - Highlighting works with/without line numbers
  - Config save/load persists across instances using JSON
  - Validation rejects invalid themes/types/extra keys

Run:
```bash
python -m pytest -v
# or on Windows
./run_tests.bat
```
All tests pass ✅

## 6) Security Considerations & Trade-offs
- **Why JSON?** Safe by design (no code execution), human-readable, sufficient for simple configs.
- **Pickle rejection heuristic**: Not a formal parser, but effectively blocks typical pickle payloads used in RCE PoCs. We intentionally **do not** fall back to pickle for backward compatibility to avoid reintroducing RCE.
- **Rate limiting**: Basic, in-memory. For production, use a shared store (Redis) or WAF.
- **Secrets & least privilege**: App should run with minimal OS permissions; consider containerization and environment hardening beyond scope of this demo.

## 7) Before/After Highlights
| Aspect | Before | After |
|---|---|---|
| Serialization | `pickle.load/loads` on untrusted data | JSON-only, UTF-8, size-bounded |
| Validation | None | Strict schema, allowed keys/types/ranges, theme whitelist |
| Import endpoint | Accepts arbitrary bytes (pickle) | `application/json` only; base64 JSON allowed |
| RCE Proof (`pwned.txt`) | Created during tests | **Not created** (payload rejected) |
| Error handling | Implicit exceptions | Explicit 400 with meaningful messages |
| Rate limiting | None | Basic per-IP limiter |

## 8) Lessons Learned
- **Never deserialize untrusted data with `pickle`**. Use safe formats (JSON, TOML, YAML safe_load) and validate.
- **Validate early**: Enforce schema before persisting or using configs.
- **Assume hostile inputs**: Add size limits, format detection, and fail-closed behavior.
- **Test for security regressions**: Keep PoC-based tests to prevent reintroduction of RCE.

## 9) References
- [CWE-502](https://cwe.mitre.org/data/definitions/502.html)
- [OWASP Deserialization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html)
- [Python docs: Pickle security](https://docs.python.org/3/library/pickle.html#security)
