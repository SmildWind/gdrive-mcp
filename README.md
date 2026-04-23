# Google Drive MCP Server

为网页版 ChatGPT 提供 Google Drive 文件管理能力（读取、上传、搜索、分享）。

**部署方式：SSH 部署到自己的 VPS（ycyun）**

---

## 快速开始（共 4 步）

### 步骤 1：Google Cloud Console 配置（一次性）

1. 打开 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建项目 → **API 和服务 → 库** → 搜索 **Google Drive API** → 启用
3. **API 和服务 → OAuth 同意屏幕** → 填写应用名称（随意）→ 保存
4. **API 和服务 → 凭据 → 创建凭据 → OAuth 客户端 ID**  
   类型选 **桌面应用** → 下载 → 保存为 `credentials.json` 放到本目录

### 步骤 2：本地授权（生成 token.json）

```bat
setup_local.bat
```

⚠️ 会自动打开浏览器，用你的 Google 账号登录并授权。完成后生成 `token.json`。

### 步骤 3：服务器初始化（仅首次）

```bash
# 在本地 PowerShell 运行（使用 SSH alias ycyun）
ssh ycyun 'bash -s' < install_server.sh
```

然后配置 nginx（修改 `nginx.conf` 中的域名）：

```bash
# 服务器上执行
cp nginx.conf /etc/nginx/sites-available/gdrive-mcp
ln -s /etc/nginx/sites-available/gdrive-mcp /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx

# 申请 SSL 证书
certbot --nginx -d mcp.你的域名.com
```

### 步骤 4：部署 / 更新

```bat
deploy.bat
```

每次更新代码后重新运行即可，自动上传文件并重启服务。

---

## ChatGPT 接入配置

部署完成后，在 ChatGPT 桌面端设置中添加 MCP Server：

```
URL: https://mcp.你的域名.com/sse
```

---

## 可用工具（12 个）

| 工具 | 功能 |
|------|------|
| `list_files` | 列出文件/文件夹，支持搜索和翻页 |
| `get_file_info` | 获取文件详情 |
| `read_file_content` | 读取文件内容（Docs/Sheets/文本） |
| `upload_file` | 上传本地文件 |
| `upload_from_text` | 将文本直接保存为云盘文件 |
| `create_folder` | 创建文件夹 |
| `move_file` | 重命名/移动文件 |
| `delete_file` | 移入回收站 |
| `get_download_url` | 获取下载链接 |
| `make_file_public` | 设为公开并返回分享链接 |
| `search_files` | 全盘搜索 |
| `get_quota_info` | 查看存储配额 |

---

## 服务管理

```bash
# 查看状态
ssh ycyun 'systemctl status gdrive-mcp'

# 查看实时日志
ssh ycyun 'journalctl -u gdrive-mcp -f'

# 手动重启
ssh ycyun 'systemctl restart gdrive-mcp'
```

---

## 安全说明

- `credentials.json` 和 `token.json` 已加入 `.gitignore`，**不会上传到 GitHub**
- Token 存储在服务器 `/opt/gdrive-mcp/token.json`，权限由 Linux 文件权限控制
- 建议给 `/opt/gdrive-mcp/` 设置 `chmod 700` 保护

---

## 本地开发模式

如果想在本地用 stdio 模式测试（无需 HTTPS）：

```bash
# 安装依赖
pip install -r requirements.txt

# 启动本地 stdio 模式
MCP_TRANSPORT=stdio python server.py
```
