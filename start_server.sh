#!/bin/bash
# Gemini Bridge REST API 启动脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting Gemini Bridge REST API..."
echo "Port: 19999"
echo "Endpoints:"
echo "  POST /chat    - Send prompt"
echo "  GET  /health  - Health check"
echo "  GET  /history - Read conversation"
echo "  POST /new     - New conversation"
echo ""

python3 "$SCRIPT_DIR/scripts/gemini_bridge.py" --port 19999
