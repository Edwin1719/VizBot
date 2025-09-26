#!/usr/bin/env python3
"""
VizBot Application Runner
Simple script to run the VizBot Streamlit application
"""

import os
import sys
import subprocess

def main():
    """Run the VizBot application"""
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Path to the main app
    app_path = os.path.join(script_dir, "src", "app.py")

    # Check if the app file exists
    if not os.path.exists(app_path):
        print(f"❌ Error: app.py not found at {app_path}")
        sys.exit(1)

    print("🚀 Starting VizBot...")
    print(f"📂 App location: {app_path}")
    print("🌐 The app will open in your default web browser")
    print("⏹️  Press Ctrl+C to stop the application")
    print("-" * 50)

    try:
        # Run streamlit
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", app_path,
            "--server.headless", "false",
            "--server.enableCORS", "false",
            "--server.enableXsrfProtection", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 VizBot stopped. Thanks for using VizBot!")
    except Exception as e:
        print(f"❌ Error running VizBot: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()