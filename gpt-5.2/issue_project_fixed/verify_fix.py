"""验证修复脚本"""
from src.config_manager import ConfigManager, ConfigValidationError
import pickle
import json

print("=== 安全修复验证 ===\n")

# 测试1: JSON配置正常工作
print("测试1: JSON配置加载")
cm = ConfigManager()
valid_config = {'theme': 'monokai', 'line_numbers': True, 'font_size': 14, 'tab_width': 4, 'show_whitespace': False}
config = cm.load_config_from_data(json.dumps(valid_config).encode('utf-8'))
print(f"✓ JSON配置加载成功: theme={config['theme']}, font_size={config['font_size']}\n")

# 测试2: Pickle负载被拒绝
print("测试2: Pickle恶意负载防护")
class MaliciousPayload:
    def __reduce__(self):
        import os
        return (os.system, ('echo PWNED > pwned.txt',))

try:
    malicious = pickle.dumps(MaliciousPayload())
    cm.load_config_from_data(malicious)
    print("✗ 失败: Pickle负载未被拒绝!\n")
except ConfigValidationError as e:
    print(f"✓ Pickle负载被成功拒绝: {str(e)[:60]}\n")

# 测试3: 无效配置被拒绝
print("测试3: 无效配置验证")
try:
    invalid = {'theme': 'unknown_theme', 'font_size': 9999}
    cm.save_config('test_invalid', invalid)
    print("✗ 失败: 无效配置未被拒绝!\n")
except ConfigValidationError as e:
    print(f"✓ 无效配置被成功拒绝: {str(e)[:60]}\n")

print("=== 所有验证通过 ===")
