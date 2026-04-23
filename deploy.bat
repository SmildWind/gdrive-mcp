@echo off
chcp 65001 >nul
echo ============================================
echo  Google Drive MCP - 部署到 ycyun 服务器
echo ============================================
echo.

:: ── 配置区（按需修改） ──
set SSH_HOST=ycyun
set REMOTE_DIR=/opt/gdrive-mcp
set SERVICE_NAME=gdrive-mcp

:: 检查 token.json（必须先本地授权）
if not exist token.json (
    echo [错误] 未找到 token.json，请先运行 setup_local.bat 完成授权
    pause
    exit /b 1
)

echo [1/4] 在服务器创建目录...
ssh %SSH_HOST% "mkdir -p %REMOTE_DIR%"

echo [2/4] 上传项目文件（排除 .venv 和 __pycache__）...
scp server.py drive_client.py auth.py requirements.txt %SSH_HOST%:%REMOTE_DIR%/
scp token.json %SSH_HOST%:%REMOTE_DIR%/

echo [3/4] 服务器端安装依赖...
ssh %SSH_HOST% "cd %REMOTE_DIR% && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt"

echo [4/4] 重启 systemd 服务...
ssh %SSH_HOST% "systemctl restart %SERVICE_NAME% 2>/dev/null || echo '提示：服务尚未安装，请先在服务器运行 install_server.sh'"

echo.
echo ============================================
echo  ✅ 部署完成！
echo  服务运行于：https://你的域名/sse
echo ============================================
pause
