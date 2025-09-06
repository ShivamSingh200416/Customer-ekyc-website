#!/usr/bin/env python3
"""
Simple script to start the eKYC Flask server with proper error handling
"""

import sys
import os
import subprocess
import time

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import flask
        import pymongo
        import google.generativeai
        import PIL
        import cv2
        import pytesseract
        print("✓ All dependencies are available")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False

def start_server():
    """Start the Flask server"""
    try:
        # Change to the src directory
        os.chdir('src')
        
        print("Starting eKYC Flask application...")
        print("Server will be available at: http://localhost:5000")
        print("Press Ctrl+C to stop the server")
        print("-" * 50)
        
        # Start the Flask application
        subprocess.run([sys.executable, 'main.py'], check=True)
        
    except KeyboardInterrupt:
        print("\n\nServer stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Server failed to start: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("eKYC Application Launcher")
    print("=" * 30)
    
    # Check dependencies first
    if not check_dependencies():
        sys.exit(1)
    
    # Start the server
    success = start_server()
    
    if not success:
        print("\n💡 Troubleshooting tips:")
        print("1. Make sure you're in the correct directory")
        print("2. Check that all environment variables are set in .env file")
        print("3. Verify MongoDB connection string is correct")
        print("4. Ensure Gemini API key is valid")
        sys.exit(1)
