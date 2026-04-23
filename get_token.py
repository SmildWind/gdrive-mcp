"""
一次性脚本：在本地完成 Google OAuth 授权，打印 GOOGLE_TOKEN_JSON 的值
把输出的内容复制到 Railway 的环境变量里即可

用法：
  python get_token.py
"""

import json
from auth import get_drive_service, TOKEN_FILE

# 触发授权流程（会弹出浏览器）
get_drive_service()

# 读取生成的 token.json 并压缩为单行
token_content = TOKEN_FILE.read_text(encoding="utf-8")
token_json = json.dumps(json.loads(token_content))  # 压缩为单行 JSON

print("\n" + "=" * 60)
print("✅ 授权成功！请将以下内容设置为 Railway 环境变量：")
print("   变量名：GOOGLE_TOKEN_JSON")
print("   变量值（复制下方整行）：")
print("=" * 60)
print(token_json)
print("=" * 60 + "\n")
