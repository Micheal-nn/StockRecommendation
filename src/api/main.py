"""
FastAPI主应用程序
"""
import asyncio
import logging
from datetime import datetime
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

# 导入模块
from src.config import config
from ..data.database import init_database, get_db
from src.analysis import recommendation_engine, strategy_manager
from src.utils import task_scheduler, notification_service
from src.utils.system_scheduler import (
    initialize_system, 
    check_and_refresh_on_startup,
    run_daily_task
)
from src.api.historical_init import historical_router
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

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

# 创建每日任务调度器
daily_scheduler = AsyncIOScheduler()

# 应用生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动和关闭时的处理"""
    import time
    startup_start = time.time()

    # 启动时
    logger.info("正在启动股票推荐系统...")

    # 1. 初始化数据库和系统（快速启动，不生成历史数据）
    try:
        logger.info("[1/4] 正在初始化数据库...")
        init_database()
        step1_time = time.time() - startup_start
        logger.info(f"✅ 数据库初始化完成 ({step1_time:.2f}秒)")

        # 系统初始化（仅检查，不生成历史数据）
        logger.info("[2/4] 正在初始化系统...")
        initialize_system()
        step2_time = time.time() - startup_start
        logger.info(f"✅ 系统初始化完成 ({step2_time:.2f}秒)")
    except Exception as e:
        logger.error(f"数据库或系统初始化失败: {e}")
        import traceback
        traceback.print_exc()
        # 不再 raise，让服务器可以启动（即使初始化失败）
        logger.warning("⚠️  初始化失败，但服务器将继续启动...")

    # 2. 启动时检查并刷新数据（移到后台任务，不阻塞启动）
    try:
        logger.info("[3/4] 配置每日定时任务...")
        # 添加每日刷新任务（不立即执行，仅在定时触发时执行）
        daily_scheduler.add_job(
            run_daily_task,
            trigger=CronTrigger(hour=0, minute=10),
            id='daily_recommendation_job',
            name='每日推荐生成任务',
            replace_existing=True
        )
        daily_scheduler.start()
        step3_time = time.time() - startup_start
        logger.info(f"✅ 每日任务调度器已启动 ({step3_time:.2f}秒)")
        logger.info("提示: 每日推荐将在 00:10 自动生成")
        logger.info("提示: 如需立即生成推荐，请访问 Web 界面或调用 /recommendations/generate API")
    except Exception as e:
        logger.error(f"每日任务调度器启动失败: {e}")

    # 3. 启动原有任务调度器（也移到后台）
    try:
        logger.info("[4/4] 正在启动任务调度器...")
        await task_scheduler.start()
        step4_time = time.time() - startup_start
        logger.info(f"✅ 任务调度器启动完成 ({step4_time:.2f}秒)")
    except Exception as e:
        logger.error(f"任务调度器启动失败: {e}")
        import traceback
        traceback.print_exc()

    total_time = time.time() - startup_start
    logger.info("=" * 60)
    logger.info(f"✅ API服务器启动完成 (总耗时: {total_time:.2f}秒)")
    logger.info("=" * 60)

    yield

    # 关闭时
    logger.info("正在关闭股票推荐系统...")

    # 停止每日调度器
    try:
        daily_scheduler.shutdown()
        logger.info("每日任务调度器已停止")
    except Exception as e:
        logger.error(f"停止每日调度器失败: {e}")

    try:
        await task_scheduler.stop()
        logger.info("任务调度器已停止")
    except Exception as e:
        logger.error(f"停止任务调度器失败: {e}")

    logger.info("系统已关闭")

# 创建FastAPI应用
app = FastAPI(
    title="智能股票推荐系统API",
    description="基于AKShare的智能股票推荐和推送系统",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含历史推荐路由
app.include_router(historical_router)

# Pydantic模型
class RecommendationResponse(BaseModel):
    """推荐响应模型"""
    stock_code: str
    stock_name: str
    recommendation: str
    score: float
    risk_level: str
    recommend_price: float
    target_price: Optional[float]
    stop_loss_price: Optional[float]
    position_size: float
    reasons: List[str]
    signals: List[str]

class StrategyInfo(BaseModel):
    """策略信息模型"""
    id: int
    name: str
    description: str
    strategy_type: str
    is_active: bool

class MarketOverview(BaseModel):
    """市场概况模型"""
    sh_index: float
    sh_change: float
    sz_index: float
    sz_change: float
    rising_count: int
    falling_count: int
    total_amount: float

# API路由

@app.get("/", response_class=HTMLResponse)
async def root():
    """根路径"""
    return """
    <html>
        <head>
            <title>智能股票推荐系统</title>
        </head>
        <body>
            <h1>📈 智能股票推荐系统</h1>
            <p>API服务正在运行</p>
            <p><a href="/docs">查看API文档</a></p>
            <p><a href="/recommendations/daily">查看今日推荐</a></p>
        </body>
    </html>
    """

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/recommendations/daily", response_model=List[RecommendationResponse])
async def get_daily_recommendations():
    """获取今日推荐"""
    try:
        recommendations = await recommendation_engine.get_active_recommendations()
        
        return [
            RecommendationResponse(
                stock_code=rec.stock_code,
                stock_name=rec.stock_name,
                recommendation=rec.recommendation,
                score=rec.score,
                risk_level=rec.risk_level,
                recommend_price=rec.recommend_price,
                target_price=rec.target_price,
                stop_loss_price=rec.stop_loss_price,
                position_size=rec.position_size,
                reasons=rec.reasons,
                signals=rec.signals
            )
            for rec in recommendations
        ]
        
    except Exception as e:
        logger.error(f"获取今日推荐失败: {e}")
        raise HTTPException(status_code=500, detail="获取推荐失败")

@app.post("/recommendations/generate")
async def generate_recommendations(background_tasks: BackgroundTasks):
    """生成推荐"""
    try:
        # 异步生成推荐
        background_tasks.add_task(
            recommendation_engine.generate_daily_recommendations
        )
        
        return {"message": "推荐生成任务已启动", "status": "processing"}
        
    except Exception as e:
        logger.error(f"启动推荐生成失败: {e}")
        raise HTTPException(status_code=500, detail="启动推荐生成失败")

@app.get("/strategies", response_model=List[StrategyInfo])
async def get_strategies():
    """获取策略列表"""
    try:
        from src.data.models import Strategy

        with get_db() as db:
            strategies = db.query(Strategy).all()
            
            return [
                StrategyInfo(
                    id=strategy.id,
                    name=strategy.name,
                    description=strategy.description,
                    strategy_type=strategy.strategy_type,
                    is_active=strategy.is_active
                )
                for strategy in strategies
            ]
            
    except Exception as e:
        logger.error(f"获取策略列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取策略列表失败")

@app.get("/market/overview", response_model=MarketOverview)
async def get_market_overview():
    """获取市场概况"""
    try:
        from src.data.models import MarketOverview

        with get_db() as db:
            latest = db.query(MarketOverview).order_by(
                MarketOverview.date.desc()
            ).first()
            
            if latest:
                return MarketOverview(
                    sh_index=latest.sh_index,
                    sh_change=latest.sh_change,
                    sz_index=latest.sz_index,
                    sz_change=latest.sz_change,
                    rising_count=latest.rising_count,
                    falling_count=latest.falling_count,
                    total_amount=latest.total_amount
                )
            else:
                # 返回默认值
                return MarketOverview(
                    sh_index=0.0,
                    sh_change=0.0,
                    sz_index=0.0,
                    sz_change=0.0,
                    rising_count=0,
                    falling_count=0,
                    total_amount=0.0
                )
                
    except Exception as e:
        logger.error(f"获取市场概况失败: {e}")
        raise HTTPException(status_code=500, detail="获取市场概况失败")

@app.post("/scheduler/status")
async def get_scheduler_status():
    """获取调度器状态"""
    try:
        status = task_scheduler.get_task_status()
        return {
            "scheduler_running": task_scheduler.running,
            "tasks": status
        }
    except Exception as e:
        logger.error(f"获取调度器状态失败: {e}")
        raise HTTPException(status_code=500, detail="获取调度器状态失败")

@app.post("/scheduler/run/{task_name}")
async def run_task_manually(task_name: str):
    """手动运行任务"""
    try:
        success = await task_scheduler.run_task_manually(task_name)
        if success:
            return {"message": f"任务 {task_name} 执行成功"}
        else:
            return {"message": f"任务 {task_name} 执行失败"}
    except Exception as e:
        logger.error(f"手动执行任务失败: {e}")
        raise HTTPException(status_code=500, detail="任务执行失败")

@app.get("/stocks/{stock_code}")
async def get_stock_info(stock_code: str):
    """获取股票信息"""
    try:
        from src.data.models import Stock

        with get_db() as db:
            stock = db.query(Stock).filter(Stock.code == stock_code).first()
            
            if stock:
                return {
                    "code": stock.code,
                    "name": stock.name,
                    "market": stock.market,
                    "industry": stock.industry,
                    "listing_date": stock.listing_date.isoformat() if stock.listing_date else None
                }
            else:
                raise HTTPException(status_code=404, detail="股票不存在")
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取股票信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取股票信息失败")

@app.get("/notifications/test")
async def test_notification(background_tasks: BackgroundTasks):
    """测试通知功能"""
    try:
        # 发送测试邮件
        from src.utils.notification import PushMessage
        
        message = PushMessage(
            title="📧 测试通知",
            content="这是一条测试通知，用于验证推送功能是否正常工作。",
            recipients=[config.email.to_addr] if config.email.to_addr else [],
            message_type="email"
        )
        
        background_tasks.add_task(
            notification_service.email_pusher.send_email, message
        )
        
        return {"message": "测试通知已发送"}
        
    except Exception as e:
        logger.error(f"发送测试通知失败: {e}")
        raise HTTPException(status_code=500, detail="发送测试通知失败")

# 错误处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return HTTPException(status_code=500, detail="服务器内部错误")

# 启动函数
def create_app():
    """创建应用实例"""
    return app

def run_server():
    """运行服务器"""
    uvicorn.run(
        "src.api.main:app",
        host=config.api.host,
        port=config.api.port,
        reload=config.api.reload,
        log_level=config.log_level.lower()
    )

if __name__ == "__main__":
    run_server()