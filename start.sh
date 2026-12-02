#!/bin/bash
# ============================================================
# AWS EC2 Production Startup Script
# Run once after SSH into your EC2 instance:
#   chmod +x start.sh
#   ./start.sh
# ============================================================

# --- 1. Update system packages ---
sudo apt update && sudo apt install -y python3 python3-pip python3-venv git

# --- 2. Create and activate virtual environment ---
python3 -m venv venv
source venv/bin/activate

# --- 3. Install all dependencies ---
pip install -r requirments.txt

# --- 4. Set up .env (copy example and fill in values) ---
# cp .env.example .env
# nano .env   ← edit with your real MONGODB_URI and SECRET_KEY

# --- 5. Start API with gunicorn (production mode) ---
# -w 4         → 4 worker processes (use: 2 x CPU cores)
# -k uvicorn   → use uvicorn workers (required for FastAPI async support)
# --bind       → listen on all interfaces, port 8000
# -D           → run as daemon (background process)
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 -D

echo "API running at http://$(curl -s ifconfig.me):8000"
echo "Swagger docs: http://$(curl -s ifconfig.me):8000/docs"
