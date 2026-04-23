"""
Google OAuth2 认证模块
支持两种模式：
  - 本地模式：读取 credentials.json + token.json（首次授权）
  - 云端模式：从环境变量 GOOGLE_TOKEN_JSON / GOOGLE_CREDENTIALS_JSON 读取
"""

import os
import json
import io
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
]

BASE_DIR = Path(__file__).parent
CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"


def get_drive_service():
    """
    获取已认证的 Google Drive API service 实例。
    优先级：
      1. 环境变量 GOOGLE_TOKEN_JSON（云端部署）
      2. 本地 token.json 文件（本地开发）
      3. 首次 OAuth 授权流程（本地 credentials.json）
    """
    creds = None

    # ── 云端模式：从环境变量读取 token ──
    token_env = os.environ.get("GOOGLE_TOKEN_JSON")
    if token_env:
        try:
            creds = Credentials.from_authorized_user_info(
                json.loads(token_env), SCOPES
            )
        except Exception as e:
            raise RuntimeError(f"解析 GOOGLE_TOKEN_JSON 失败: {e}")

    # ── 本地模式：读取 token.json 文件 ──
    elif TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    # ── 刷新过期 token ──
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        # 本地运行时回写刷新后的 token
        if not token_env:
            TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    # ── 首次授权（仅本地可用） ──
    if not creds or not creds.valid:
        if not CREDENTIALS_FILE.exists():
            raise FileNotFoundError(
                "❌ 未找到认证信息！\n"
                "云端：请设置环境变量 GOOGLE_TOKEN_JSON\n"
                f"本地：请将 credentials.json 放至 {CREDENTIALS_FILE}\n"
                "详情见 README.md"
            )
        creds_env = os.environ.get("GOOGLE_CREDENTIALS_JSON")
        if creds_env:
            creds_info = json.loads(creds_env)
            flow = InstalledAppFlow.from_client_config(creds_info, SCOPES)
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES
            )
        creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        print(
            "\n✅ 授权成功！请将以下内容设置为云端环境变量 GOOGLE_TOKEN_JSON:\n"
            f"{creds.to_json()}\n"
        )

    return build("drive", "v3", credentials=creds)
