#!/usr/bin/env python3
"""
Script to run SDTI dashboard
"""

import subprocess
import sys
import os

def run_dashboard():
    """Runs the SDTI dashboard."""
    print("🚀 Starting SDTI Dashboard...")
    print("📊 Access: http://localhost:8501")
    print("⏹️  To stop: Ctrl+C")
    print("-" * 50)
    
    try:
        # Run streamlit
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "dashboard.py",
            "--server.port", "8501",
            "--server.address", "0.0.0.0",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error running dashboard: {e}")

if __name__ == "__main__":
    run_dashboard()
