#!/usr/bin/env python3
"""
Startup script to fix Python path before running the application
"""
import sys
import os

# Add LivePortrait src directory to Python path BEFORE any imports
liveportrait_path = os.path.join(os.path.dirname(__file__), 'app', 'utils', 'liveportrait_src')
liveportrait_path = os.path.abspath(liveportrait_path)

if liveportrait_path not in sys.path:
    sys.path.insert(0, liveportrait_path)
    print(f"[STARTUP] Added to Python path: {liveportrait_path}")

# Now start uvicorn
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
