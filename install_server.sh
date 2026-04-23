#!/bin/bash
# 在 ycyun 服务器上运行一次，完成环境初始化
# 用法：ssh ycyun 'bash -s' < install_server.sh
# 或：ssh ycyun，然后手动执行

set -e

INSTALL_DIR=/opt/gdrive-mcp
SERVICE_NAME=gdrive-mcp
SERVICE_USER=root   # 可改为专用用户

echo "=== [1/4] 安装 Python3 & pip （如未安装）==="
apt-get update -q && apt-get install -y -q python3 python3-pip python3-venv nginx certbot python3-certbot-nginx

echo "=== [2/4] 创建安装目录 ==="
mkdir -p $INSTALL_DIR

echo "=== [3/4] 安装 systemd 服务 ==="
cat > /etc/systemd/system/${SERVICE_NAME}.service << 'EOF'
[Unit]
Description=Google Drive MCP Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/gdrive-mcp
ExecStart=/opt/gdrive-mcp/.venv/bin/python server.py
Restart=always
RestartSec=5
Environment=MCP_TRANSPORT=sse
Environment=PORT=8000
Environment=HOST=127.0.0.1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ${SERVICE_NAME}

echo "=== [4/4] 完成 ==="
echo ""
echo "后续步骤："
echo "  1. 从本地执行 deploy.bat 上传代码"
echo "  2. systemctl start ${SERVICE_NAME}"
echo "  3. 配置 nginx + SSL（见 nginx.conf）"
echo "  4. certbot --nginx -d 你的域名"
