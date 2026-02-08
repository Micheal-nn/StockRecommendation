"""
启动Web界面脚本
使用方法:
1. python start_web.py
2. 或者: streamlit run src/ui/streamlit_app.py
"""
import sys
import io
import subprocess

# Fix Windows encoding issue
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("正在启动Web界面...")

# 启动Streamlit
subprocess.run([sys.executable, "-m", "streamlit", "run", "src/ui/streamlit_app.py"])
