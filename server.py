"""
Google Drive MCP Server
传输方式：SSE（HTTP）→ 支持网页版 ChatGPT 远程连接
本地开发同样可以用 stdio 模式（设置环境变量 MCP_TRANSPORT=stdio）
"""

import os
from typing import Optional

from mcp.server.fastmcp import FastMCP
from auth import get_drive_service
import drive_client as dc

# ── MCP Server 初始化 ──
mcp = FastMCP(
    "google-drive",
    description="操作你的 Google Drive：列出、读取、上传、搜索、分享文件",
)

# 懒加载 Drive service（首次 tool 调用时初始化）
_service = None


def _get_service():
    global _service
    if _service is None:
        _service = get_drive_service()
    return _service


# ────────────────────────────────────────────
#  Tools
# ────────────────────────────────────────────

@mcp.tool()
async def list_files(
    folder_id: Optional[str] = None,
    query: Optional[str] = None,
    page_size: int = 30,
    page_token: Optional[str] = None,
) -> dict:
    """
    列出 Google Drive 中的文件和文件夹。
    - folder_id: 指定文件夹 ID（默认列出根目录）
    - query: 按文件名关键词过滤
    - page_size: 每页数量（默认 30，最大 100）
    - page_token: 翻页令牌（上次返回的 nextPageToken）
    """
    return dc.list_files(_get_service(), folder_id, query, page_size, page_token)


@mcp.tool()
async def get_file_info(file_id: str) -> dict:
    """
    获取文件或文件夹的详细信息（名称、类型、大小、修改时间、分享状态等）。
    - file_id: 文件/文件夹的 Google Drive ID
    """
    return dc.get_file_info(_get_service(), file_id)


@mcp.tool()
async def read_file_content(file_id: str) -> str:
    """
    读取文件内容并以文本形式返回。
    支持：Google Docs（→纯文本）、Sheets（→CSV）、Slides（→纯文本）、TXT、JSON、代码文件等。
    二进制文件（图片、PDF、视频）会返回提示信息，建议改用 get_download_url。
    - file_id: 文件的 Google Drive ID
    """
    return dc.read_file_content(_get_service(), file_id)


@mcp.tool()
async def upload_file(
    local_path: str,
    file_name: str,
    folder_id: Optional[str] = None,
) -> dict:
    """
    上传本地文件到 Google Drive。
    - local_path: 本地文件的绝对路径
    - file_name: 上传后在云盘中显示的文件名
    - folder_id: 目标文件夹 ID（不填则上传到根目录）
    """
    return dc.upload_file(_get_service(), local_path, file_name, folder_id)


@mcp.tool()
async def upload_from_text(
    content: str,
    file_name: str,
    folder_id: Optional[str] = None,
) -> dict:
    """
    将文本内容直接保存为 Google Drive 文件，无需本地文件。
    适合保存 AI 生成的报告、代码、笔记等。
    - content: 要保存的文本内容
    - file_name: 文件名（如 report.txt, notes.md）
    - folder_id: 目标文件夹 ID（不填则保存到根目录）
    """
    return dc.upload_from_text(_get_service(), content, file_name, folder_id)


@mcp.tool()
async def create_folder(
    name: str,
    parent_id: Optional[str] = None,
) -> dict:
    """
    在 Google Drive 中创建新文件夹。
    - name: 文件夹名称
    - parent_id: 父文件夹 ID（不填则在根目录创建）
    """
    return dc.create_folder(_get_service(), name, parent_id)


@mcp.tool()
async def move_file(
    file_id: str,
    new_name: Optional[str] = None,
    new_parent_id: Optional[str] = None,
) -> dict:
    """
    重命名或移动 Google Drive 中的文件/文件夹（可同时操作）。
    - file_id: 要操作的文件 ID
    - new_name: 新文件名（不填则保持不变）
    - new_parent_id: 目标文件夹 ID（不填则不移动）
    """
    return dc.move_file(_get_service(), file_id, new_name, new_parent_id)


@mcp.tool()
async def delete_file(file_id: str) -> str:
    """
    将文件/文件夹移入 Google Drive 回收站（可恢复，不永久删除）。
    - file_id: 要删除的文件/文件夹 ID
    """
    return dc.delete_file(_get_service(), file_id)


@mcp.tool()
async def get_download_url(file_id: str) -> dict:
    """
    获取文件的查看链接和直接下载链接。
    注意：若文件未公开分享，链接仅限有权限的用户访问。
    建议配合 make_file_public 使用以获得公开链接。
    - file_id: 文件 ID
    """
    return dc.get_download_url(_get_service(), file_id)


@mcp.tool()
async def make_file_public(file_id: str) -> str:
    """
    将文件设为公开可读（任何人可通过链接访问），并返回公开下载 URL。
    适合需要将文件分享给他人或提供给外部系统的场景。
    - file_id: 要公开的文件 ID
    """
    return dc.make_file_public(_get_service(), file_id)


@mcp.tool()
async def search_files(
    query: str,
    file_type: Optional[str] = None,
    page_size: int = 20,
) -> list:
    """
    在整个 Google Drive 中按关键词搜索文件。
    - query: 搜索关键词（匹配文件名）
    - file_type: MIME 类型过滤，如 "image/"、"application/pdf"、"video/"
    - page_size: 返回结果数量（默认 20）
    """
    return dc.search_files(_get_service(), query, file_type, page_size)


@mcp.tool()
async def get_quota_info() -> dict:
    """
    查看 Google Drive 存储空间使用情况（总量、已用、回收站占用）。
    """
    return dc.get_quota_info(_get_service())


# ────────────────────────────────────────────
#  启动入口
# ────────────────────────────────────────────

if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "sse")
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")

    if transport == "stdio":
        # 本地开发 / 桌面 ChatGPT 模式
        mcp.run(transport="stdio")
    else:
        # 云端部署 / 网页 ChatGPT 模式
        print(f"🚀 Google Drive MCP Server running at http://{host}:{port}/sse")
        mcp.run(transport="sse", host=host, port=port)
