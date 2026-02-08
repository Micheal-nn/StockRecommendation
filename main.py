"""
主程序入口
"""
import asyncio
import logging
import argparse
from pathlib import Path

from src.config import config
from src.data import init_database
from src.utils import task_scheduler, notification_service

# 配置日志
logging.basicConfig(
    level=config.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

async def init_system():
    """初始化系统"""
    try:
        logger.info("正在初始化股票推荐系统...")
        
        # 初始化数据库
        init_database()
        logger.info("数据库初始化完成")
        
        # 启动任务调度器
        await task_scheduler.start()
        logger.info("任务调度器启动完成")
        
        logger.info("系统初始化完成")
        
    except Exception as e:
        logger.error(f"系统初始化失败: {e}")
        raise

async def run_web_interface():
    """运行Web界面"""
    try:
        import streamlit.web.cli as stcli
        import sys
        
        # 启动Streamlit
        sys.argv = [
            "streamlit",
            "run",
            "src/ui/streamlit_app.py",
            "--server.port", "8501",
            "--server.address", "localhost"
        ]
        
        sys.exit(stcli.main())
        
    except Exception as e:
        logger.error(f"启动Web界面失败: {e}")
        raise

def run_api_server():
    """运行API服务器"""
    try:
        from src.api import run_server
        run_server()
        
    except Exception as e:
        logger.error(f"启动API服务器失败: {e}")
        raise

async def generate_recommendations_once():
    """生成一次推荐"""
    try:
        logger.info("开始生成推荐...")
        
        # 初始化系统
        await init_system()
        
        # 生成推荐
        from src.analysis import recommendation_engine
        recommendations = await recommendation_engine.generate_daily_recommendations()
        
        if recommendations:
            # 保存推荐
            success = await recommendation_engine.save_recommendations(recommendations)
            
            if success:
                # 发送推送
                await notification_service.send_daily_recommendations(recommendations)
                logger.info(f"推荐生成完成，共 {len(recommendations)} 只股票")
            else:
                logger.error("保存推荐失败")
        else:
            logger.info("今日无推荐内容")
        
        # 关闭系统
        await task_scheduler.stop()
        
    except Exception as e:
        logger.error(f"生成推荐失败: {e}")
        raise

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="智能股票推荐系统")
    
    parser.add_argument(
        "command",
        choices=["init", "web", "api", "recommend", "scheduler"],
        help="运行模式"
    )
    
    parser.add_argument(
        "--init-db",
        action="store_true",
        help="初始化数据库"
    )
    
    args = parser.parse_args()
    
    if args.command == "init" or args.init_db:
        # 初始化数据库
        asyncio.run(init_system())
        
    elif args.command == "web":
        # 启动Web界面
        asyncio.run(run_web_interface())
        
    elif args.command == "api":
        # 启动API服务器
        run_api_server()
        
    elif args.command == "recommend":
        # 生成推荐
        asyncio.run(generate_recommendations_once())
        
    elif args.command == "scheduler":
        # 运行调度器（仅用于测试）
        asyncio.run(init_system())
        
        # 保持运行
        try:
            while True:
                asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("用户中断，正在关闭...")
            asyncio.run(task_scheduler.stop())

if __name__ == "__main__":
    main()