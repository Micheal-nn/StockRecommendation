#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stock Recommendation System - Quick Initialization Tool

Simple version that doesn't have circular import issues
"""

import sys
import signal
import time
import os

# Ensure UTF-8 encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
else:
    os.environ['PYTHONIOENCODING'] = 'utf-8'

sys.path.insert(0, '.')

def signal_handler(signum, frame):
    print("\n\n[WARNING] Interrupt received, exiting...")
    sys.exit(1)

signal.signal(signal.SIGINT, signal_handler)
if sys.platform != 'win32':
    signal.signal(signal.SIGTERM, signal_handler)

def main():
    print("=" * 60)
    print("Stock Recommendation System - Quick Init")
    print("=" * 60)
    print()
    print("This will:")
    print("  1. Initialize database tables")
    print("  2. Skip historical data generation")
    print("  3. Let the system generate data on demand")
    print()
    print("Note: Run 'python start_api.py' to start the server")
    print("      Historical data will be generated when needed")
    print()
    print("Press Ctrl+C to cancel...")
    print()
    
    try:
        start_time = time.time()
        
        # Import and initialize database
        print("[1/2] Importing database module...")
        sys.stdout.flush()
        from src.data.database import create_tables
        
        print("[2/2] Creating database tables...")
        sys.stdout.flush()
        create_tables()
        
        total_time = time.time() - start_time
        
        print()
        print("=" * 60)
        print("[OK] Database initialized successfully!")
        print("=" * 60)
        print()
        print(f"[Time] {total_time:.2f}s")
        print()
        print("[Next Steps]")
        print("  1. python start_api.py  (Start API server)")
        print("  2. python start_web.py  (Start web interface)")
        print()
        print("Historical data will be generated on first access.")
        print()
        return 0
        
    except Exception as e:
        print()
        print("=" * 60)
        print("[ERROR] Initialization failed")
        print("=" * 60)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print()
        print("-" * 60)
        print("[WARNING] Interrupt received")
        print("-" * 60)
        sys.exit(1)
