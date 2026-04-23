@echo off
chcp 65001 >nul
echo ============================================
echo  Google Drive MCP - 本地首次授权
echo ============================================
echo.

:: 检查 credentials.json
if not exist credentials.json (
    echo [错误] 未找到 credentials.json
    echo 请从 Google Cloud Console 下载后放到本目录
    pause
    exit /b 1
)

:: 安装依赖（如果没有 venv 就创建）
if not exist .venv (
    echo [1/3] 创建虚拟环境...
    python -m venv .venv
)

echo [2/3] 安装依赖...
.venv\Scripts\pip install -q -r requirements.txt

echo [3/3] 启动授权流程（浏览器将自动打开）...
echo.
set MCP_TRANSPORT=stdio
.venv\Scripts\python auth.py

echo.
echo ============================================
if exist token.json (
    echo  ✅ 授权成功！token.json 已生成
    echo  下一步：运行 deploy.bat 将服务部署到服务器
) else (
    echo  ❌ 授权失败，请重试
)
echo ============================================
pause
