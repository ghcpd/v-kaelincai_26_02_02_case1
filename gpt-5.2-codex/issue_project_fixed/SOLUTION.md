# Solution Report

## Problem Analysis
The original implementation used Python `pickle` to deserialize user-supplied configuration bytes. Pickle deserialization executes arbitrary code via crafted `__reduce__` payloads, enabling remote code execution. Attackers can inject malicious payloads to run system commands when deserialized.

## Solution Approach
1. **Remove pickle usage** for untrusted data.
2. **Replace with JSON** parsing using UTF-8 decoding and strict schema validation.
3. **Validate inputs** with `jsonschema` to enforce required keys and types.
4. **Apply size limits** on configuration payloads.
5. **Harden endpoints** with explicit error handling and safe defaults.

## Technical Details
- Implemented `ConfigManager` with:
  - `load_config_from_data()` using JSON only.
  - `save_config_to_data()` for safe serialization.
  - Schema validation with `jsonschema`.
- Updated Flask endpoints to reject non-JSON config data and oversized payloads.
- Added security tests to ensure malicious pickle payloads are rejected and do not execute.

## Before/After Comparison
**Before**: `pickle.loads()` on user bytes → arbitrary code execution.

**After**: `json.loads()` with schema validation → safe, restricted input only.

## Testing Strategy
- **Security tests** validate that pickle payloads are rejected and `pwned.txt` is not created.
- **Functional tests** ensure highlighting works and config serialization round-trips.
- `pytest -v` runs all tests.

## Security Considerations
- JSON-only deserialization removes executable object support.
- Schema validation blocks unexpected or malicious keys.
- Payload size limits reduce resource abuse.

## Lessons Learned
- Never deserialize untrusted data with `pickle`.
- Apply strict input validation and size limits for all user data.
- Prefer safe serialization formats like JSON for configuration.
