"""
启动API服务器脚本
使用方法:
1. python start_api.py
2. 或者: uvicorn src.api.main:app --host 0.0.0.0 --port 8000

启动时间: 应在 10-30 秒内完成
"""
import sys
import io
import time
import signal
from datetime import datetime

# Fix Windows encoding issue
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# 全局变量，用于控制超时
startup_complete = False
startup_error = None

def signal_handler(signum, frame):
    """信号处理函数"""
    print("\n⚠️  收到中断信号，正在关闭...")
    sys.exit(0)

# 设置信号处理器
if sys.platform != 'win32':
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

print("=" * 60)
print("🚀 智能股票推荐系统 - API服务器启动")
print("=" * 60)
print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# 记录启动步骤
start_time = time.time()

print("[1/5] 检查环境配置...")
try:
    import os
    from pathlib import Path

    # 检查数据目录
    data_dir = Path("data")
    if not data_dir.exists():
        data_dir.mkdir(parents=True, exist_ok=True)
        print("  ✓ 创建数据目录")

    # 检查日志目录
    logs_dir = Path("logs")
    if not logs_dir.exists():
        logs_dir.mkdir(parents=True, exist_ok=True)
        print("  ✓ 创建日志目录")

    # 检查.env文件
    env_file = Path(".env")
    if not env_file.exists():
        print("  ⚠️  警告: .env 文件不存在，将使用默认配置")
        print("  提示: 运行 'cp .env.example .env' 创建配置文件")
    else:
        print("  ✓ 环境配置文件存在")

    step1_time = time.time()
    print(f"  ⏱️  耗时: {(step1_time - start_time):.2f}秒")
except Exception as e:
    print(f"  ✗ 环境检查失败: {e}")
    sys.exit(1)

print()
print("[2/5] 加载模块...")
try:
    # 加载必需模块
    import uvicorn
    from fastapi import FastAPI
    print("  ✓ uvicorn 和 fastapi 加载成功")

    # 延迟加载其他模块（在 uvicorn.run 时才加载）
    step2_time = time.time()
    print(f"  ⏱️  耗时: {(step2_time - step1_time):.2f}秒")
except ImportError as e:
    print(f"  ✗ 模块加载失败: {e}")
    print("  解决: 运行 'pip install -r requirements.txt'")
    sys.exit(1)
except Exception as e:
    print(f"  ✗ 模块加载失败: {e}")
    sys.exit(1)

print()
print("[3/5] 启动API服务器...")
try:
    step3_start = time.time()

    # 打印提示信息
    print("  正在启动 FastAPI 服务器...")
    print("  地址: http://0.0.0.0:8000")
    print("  API文档: http://localhost:8000/docs")
    print("  注意: 首次启动可能需要 10-30 秒初始化数据库")
    print()
    print("-" * 60)
    print()

    # 使用超时控制启动 uvicorn
    import subprocess

    # 启动 uvicorn 进程
    uvicorn_process = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "src.api.main:app",
            "--host", "0.0.0.0",
            "--port", "8000",
            "--log-level", "warning"
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # 等待 2 秒让服务器启动
    time.sleep(2)

    # 检查进程是否还在运行
    if uvicorn_process.poll() is None:
        # 服务器正在运行
        print()
        print("=" * 60)
        print(f"✅ API服务器已启动!")
        print(f"⏰ 启动完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        total_time = time.time() - start_time
        print(f"⏱️  总启动时间: {total_time:.2f}秒")
        print("=" * 60)
        print()
        print("📌 提示:")
        print("  - 访问 http://localhost:8000 查看 API")
        print("  - 访问 http://localhost:8000/docs 查看API文档")
        print("  - 按 Ctrl+C 停止服务器")
        print()

        # 等待进程结束（会一直运行直到用户按 Ctrl+C）
        uvicorn_process.wait()
    else:
        # 服务器启动失败
        stdout, stderr = uvicorn_process.communicate()
        print()
        print("-" * 60)
        print(f"✗ API服务器启动失败!")
        print("-" * 60)
        if stderr:
            print(f"错误输出:\n{stderr}")
        sys.exit(1)

except KeyboardInterrupt:
    print()
    print("-" * 60)
    print("⏹️  收到中断信号，正在关闭服务器...")
    print("-" * 60)
    # 尝试终止 uvicorn 进程
    if 'uvicorn_process' in locals():
        uvicorn_process.terminate()
    sys.exit(0)
except Exception as e:
    print()
    print("-" * 60)
    print(f"✗ API服务器启动失败: {e}")
    print("-" * 60)
    import traceback
    traceback.print_exc()
    sys.exit(1)
