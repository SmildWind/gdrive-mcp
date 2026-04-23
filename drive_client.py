"""
Google Drive API 封装层
所有 API 调用集中在此，server.py 只负责 MCP tool 定义
"""

import io
import mimetypes
from typing import Optional

from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload, MediaInMemoryUpload
from googleapiclient.errors import HttpError

# Google Workspace MIME → 导出格式映射
EXPORT_MAP = {
    "application/vnd.google-apps.document": (
        "text/plain",
        ".txt",
    ),
    "application/vnd.google-apps.spreadsheet": (
        "text/csv",
        ".csv",
    ),
    "application/vnd.google-apps.presentation": (
        "text/plain",
        ".txt",
    ),
}

FIELDS_FILE = "id, name, mimeType, size, modifiedTime, parents, webViewLink, webContentLink, shared"


def list_files(
    service,
    folder_id: Optional[str] = None,
    query: Optional[str] = None,
    page_size: int = 30,
    page_token: Optional[str] = None,
) -> dict:
    """列出文件，支持文件夹过滤和关键词搜索"""
    q_parts = ["trashed = false"]
    if folder_id:
        q_parts.append(f"'{folder_id}' in parents")
    if query:
        q_parts.append(f"name contains '{query}'")
    q = " and ".join(q_parts)

    result = (
        service.files()
        .list(
            q=q,
            pageSize=page_size,
            pageToken=page_token,
            fields=f"nextPageToken, files({FIELDS_FILE})",
            orderBy="modifiedTime desc",
        )
        .execute()
    )
    return {
        "files": result.get("files", []),
        "nextPageToken": result.get("nextPageToken"),
    }


def get_file_info(service, file_id: str) -> dict:
    """获取单个文件/文件夹详情"""
    return service.files().get(fileId=file_id, fields=FIELDS_FILE).execute()


def read_file_content(service, file_id: str) -> str:
    """
    读取文件内容：
    - Google Docs/Sheets/Slides → 导出为纯文本/CSV
    - 普通文本文件 → 直接下载
    - 二进制文件 → 返回提示信息
    """
    info = get_file_info(service, file_id)
    mime = info.get("mimeType", "")

    # Google Workspace 文件 → 导出
    if mime in EXPORT_MAP:
        export_mime, _ = EXPORT_MAP[mime]
        data = service.files().export(fileId=file_id, mimeType=export_mime).execute()
        if isinstance(data, bytes):
            return data.decode("utf-8", errors="replace")
        return str(data)

    # 文本类文件 → 直接下载
    text_mimes = ("text/", "application/json", "application/xml", "application/javascript")
    if any(mime.startswith(t) for t in text_mimes):
        request = service.files().get_media(fileId=file_id)
        buf = io.BytesIO()
        downloader = MediaIoBaseDownload(buf, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buf.getvalue().decode("utf-8", errors="replace")

    return f"[二进制文件，类型: {mime}，大小: {info.get('size', '未知')} 字节，请使用 get_download_url 获取下载链接]"


def upload_file(service, local_path: str, file_name: str, folder_id: Optional[str] = None) -> dict:
    """上传本地文件到 Google Drive"""
    mime_type, _ = mimetypes.guess_type(local_path)
    mime_type = mime_type or "application/octet-stream"

    metadata = {"name": file_name}
    if folder_id:
        metadata["parents"] = [folder_id]

    media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)
    file = service.files().create(body=metadata, media_body=media, fields=FIELDS_FILE).execute()
    return file


def upload_from_text(service, content: str, file_name: str, folder_id: Optional[str] = None) -> dict:
    """将文本内容直接写入 Google Drive（无需本地文件）"""
    mime_type = "text/plain"
    metadata = {"name": file_name}
    if folder_id:
        metadata["parents"] = [folder_id]

    media = MediaInMemoryUpload(content.encode("utf-8"), mimetype=mime_type)
    file = service.files().create(body=metadata, media_body=media, fields=FIELDS_FILE).execute()
    return file


def create_folder(service, name: str, parent_id: Optional[str] = None) -> dict:
    """创建文件夹"""
    metadata = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        metadata["parents"] = [parent_id]
    return service.files().create(body=metadata, fields=FIELDS_FILE).execute()


def move_file(service, file_id: str, new_name: Optional[str] = None, new_parent_id: Optional[str] = None) -> dict:
    """重命名 / 移动文件"""
    body = {}
    if new_name:
        body["name"] = new_name

    kwargs = {"fileId": file_id, "fields": FIELDS_FILE}
    if body:
        kwargs["body"] = body
    if new_parent_id:
        current = service.files().get(fileId=file_id, fields="parents").execute()
        old_parents = ",".join(current.get("parents", []))
        kwargs["addParents"] = new_parent_id
        kwargs["removeParents"] = old_parents

    return service.files().update(**kwargs).execute()


def delete_file(service, file_id: str) -> str:
    """将文件移入回收站"""
    service.files().update(fileId=file_id, body={"trashed": True}).execute()
    return f"文件 {file_id} 已移入回收站"


def make_file_public(service, file_id: str) -> str:
    """设为公开可读，返回分享链接"""
    service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()
    info = service.files().get(fileId=file_id, fields="webViewLink, webContentLink").execute()
    return info.get("webContentLink") or info.get("webViewLink") or f"https://drive.google.com/file/d/{file_id}/view"


def get_download_url(service, file_id: str) -> dict:
    """获取文件下载链接（需要文件已公开或有权限）"""
    info = service.files().get(fileId=file_id, fields="id,name,webViewLink,webContentLink,shared").execute()
    return {
        "fileId": file_id,
        "name": info.get("name"),
        "shared": info.get("shared", False),
        "webViewLink": info.get("webViewLink"),
        "webContentLink": info.get("webContentLink"),
        "directDownload": f"https://drive.google.com/uc?export=download&id={file_id}",
    }


def search_files(service, query: str, file_type: Optional[str] = None, page_size: int = 20) -> list:
    """全盘搜索，支持按类型过滤"""
    q_parts = [f"name contains '{query}'", "trashed = false"]
    if file_type:
        q_parts.append(f"mimeType contains '{file_type}'")
    q = " and ".join(q_parts)

    result = (
        service.files()
        .list(q=q, pageSize=page_size, fields=f"files({FIELDS_FILE})", orderBy="modifiedTime desc")
        .execute()
    )
    return result.get("files", [])


def get_quota_info(service) -> dict:
    """查询云盘存储配额"""
    info = service.about().get(fields="storageQuota, user").execute()
    quota = info.get("storageQuota", {})

    def fmt(val):
        if val is None:
            return "无限制"
        v = int(val)
        if v >= 1 << 30:
            return f"{v / (1 << 30):.2f} GB"
        if v >= 1 << 20:
            return f"{v / (1 << 20):.2f} MB"
        return f"{v / 1024:.2f} KB"

    return {
        "user": info.get("user", {}).get("displayName", ""),
        "limit": fmt(quota.get("limit")),
        "usage": fmt(quota.get("usage")),
        "usageInDrive": fmt(quota.get("usageInDrive")),
        "usageInTrash": fmt(quota.get("usageInTrash")),
    }
