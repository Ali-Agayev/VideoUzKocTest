#!/bin/sh
# --- CLEAR RUNPOD MEMORY ON RESTART ---
rm -rf /tmp/* /root/.cache/* 2>/dev/null || true

python3 -u /app/handler.py
