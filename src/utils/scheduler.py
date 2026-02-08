"""
任务调度器
"""
import asyncio
import logging
from datetime import datetime, time, timedelta
from typing import Callable, List, Optional
from dataclasses import dataclass
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from ..config.settings import config
from ..analysis import recommendation_engine
from ..utils.notification import notification_service
from ..data.database import get_db
from ..data.models import MarketOverview

logger = logging.getLogger(__name__)

@dataclass
class ScheduledTask:
    """定时任务"""
    name: str
    func: Callable
    trigger: CronTrigger
    enabled: bool = True
    description: str = ""

class TaskScheduler:
    """任务调度器"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.tasks: List[ScheduledTask] = []
        self.running = False
    
    def setup_tasks(self):
        """设置定时任务"""
        
        # 每日推荐任务
        if config.scheduler.enabled:
            daily_task = ScheduledTask(
                name="daily_recommendation",
                func=self._generate_daily_recommendations,
                trigger=CronTrigger(
                    hour=int(config.scheduler.daily_push_time.split(':')[0]),
                    minute=int(config.scheduler.daily_push_time.split(':')[1]),
                    timezone='Asia/Shanghai'
                ),
                description="生成并推送每日股票推荐"
            )
            self.tasks.append(daily_task)
            
            # 数据更新任务
            data_update_task = ScheduledTask(
                name="data_update",
                func=self._update_market_data,
                trigger=CronTrigger(
                    hour=int(config.scheduler.data_update_time.split(':')[0]),
                    minute=int(config.scheduler.data_update_time.split(':')[1]),
                    timezone='Asia/Shanghai'
                ),
                description="更新市场数据"
            )
            self.tasks.append(data_update_task)
            
            # 每小时检查市场状态
            market_check_task = ScheduledTask(
                name="market_check",
                func=self._check_market_status,
                trigger=IntervalTrigger(hours=1),
                description="检查市场状态和异常"
            )
            self.tasks.append(market_check_task)
        
        # 添加任务到调度器
        for task in self.tasks:
            if task.enabled:
                self.scheduler.add_job(
                    task.func,
                    trigger=task.trigger,
                    id=task.name,
                    name=task.description,
                    replace_existing=True
                )
                logger.info(f"已添加定时任务: {task.name} - {task.description}")
    
    async def start(self):
        """启动调度器"""
        if not self.running:
            self.setup_tasks()
            self.scheduler.start()
            self.running = True
            logger.info("任务调度器已启动")
    
    async def stop(self):
        """停止调度器"""
        if self.running:
            self.scheduler.shutdown()
            self.running = False
            logger.info("任务调度器已停止")
    
    async def _generate_daily_recommendations(self):
        """生成每日推荐"""
        try:
            logger.info("开始生成每日推荐...")
            
            # 检查是否是交易日
            if not await self._is_trading_day():
                logger.info("非交易日，跳过推荐生成")
                return
            
            # 生成推荐
            recommendations = await recommendation_engine.generate_daily_recommendations()
            
            if recommendations:
                # 保存推荐到数据库
                success = await recommendation_engine.save_recommendations(recommendations)
                
                if success:
                    # 发送推送通知
                    await notification_service.send_daily_recommendations(recommendations)
                    logger.info(f"每日推荐生成完成，共 {len(recommendations)} 只股票")
                else:
                    logger.error("保存推荐失败")
            else:
                logger.info("今日无推荐内容")
            
        except Exception as e:
            logger.error(f"生成每日推荐失败: {e}")
            # 发送错误通知
            await notification_service.send_market_alert(
                "推荐生成失败", 
                f"系统在生成今日推荐时遇到错误: {str(e)}"
            )
    
    async def _update_market_data(self):
        """更新市场数据"""
        try:
            logger.info("开始更新市场数据...")
            
            from ..data.collector import data_collector
            
            # 获取市场概况
            market_data = await data_collector.get_market_overview()
            
            if market_data:
                # 保存到数据库
                with get_db() as db:
                    overview = MarketOverview(
                        date=datetime.now(),
                        sh_index=market_data.get('sh_index', {}).get('price', 0),
                        sh_change=market_data.get('sh_index', {}).get('change_pct', 0),
                        sz_index=market_data.get('sz_index', {}).get('price', 0),
                        sz_change=market_data.get('sz_index', {}).get('change_pct', 0),
                        total_amount=market_data.get('total_amount', 0),
                        rising_count=market_data.get('rising_count', 0),
                        falling_count=market_data.get('falling_count', 0),
                        limit_up_count=market_data.get('limit_up_count', 0),
                        limit_down_count=market_data.get('limit_down_count', 0)
                    )
                    
                    db.add(overview)
                    db.commit()
                
                logger.info("市场数据更新完成")
            
            # 更新股票基础数据
            await self._update_stock_basic_data()
            
        except Exception as e:
            logger.error(f"更新市场数据失败: {e}")
    
    async def _update_stock_basic_data(self):
        """更新股票基础数据"""
        try:
            from ..data.collector import data_collector
            from ..data.models import Stock
            
            # 获取股票列表
            stock_list = await data_collector.get_stock_list()
            
            if not stock_list.empty:
                with get_db() as db:
                    for _, row in stock_list.iterrows():
                        stock_code = row['code']
                        stock_name = row['name']
                        
                        # 检查是否已存在
                        existing_stock = db.query(Stock).filter(Stock.code == stock_code).first()
                        
                        if not existing_stock:
                            # 创建新股票记录
                            stock = Stock(
                                code=stock_code,
                                name=stock_name,
                                market='SH' if stock_code.startswith('6') else 'SZ',
                                is_active=True
                            )
                            db.add(stock)
                    
                    db.commit()
                    logger.info(f"更新了 {len(stock_list)} 只股票的基础数据")
            
        except Exception as e:
            logger.error(f"更新股票基础数据失败: {e}")
    
    async def _check_market_status(self):
        """检查市场状态"""
        try:
            # 检查系统运行状态
            now = datetime.now()
            
            # 检查推荐是否已生成
            with get_db() as db:
                from ..data.models import Recommendation
                
                today_recs = db.query(Recommendation).filter(
                    Recommendation.recommend_date >= now.date()
                ).count()
                
                if now.time() > time(10, 0) and today_recs == 0 and await self._is_trading_day():
                    logger.warning("交易日10点后仍未生成推荐，可能存在问题")
                    
                    await notification_service.send_market_alert(
                        "推荐缺失提醒",
                        f"截至 {now.strftime('%H:%M')}，今日推荐尚未生成，请检查系统状态。"
                    )
            
        except Exception as e:
            logger.error(f"检查市场状态失败: {e}")
    
    async def _is_trading_day(self) -> bool:
        """判断是否为交易日"""
        try:
            now = datetime.now()
            
            # 周末不是交易日
            if now.weekday() >= 5:  # 周六、周日
                return False
            
            # TODO: 可以添加节假日判断逻辑
            # 这里简化处理，假设工作日都是交易日
            return True
            
        except Exception as e:
            logger.error(f"判断交易日失败: {e}")
            return True  # 默认认为是交易日
    
    def get_task_status(self) -> List[dict]:
        """获取任务状态"""
        status = []
        
        for task in self.tasks:
            job = self.scheduler.get_job(task.name)
            status.append({
                'name': task.name,
                'description': task.description,
                'enabled': task.enabled,
                'next_run': job.next_run_time.isoformat() if job else None,
                'trigger': str(job.trigger) if job else '未调度'
            })
        
        return status
    
    async def run_task_manually(self, task_name: str) -> bool:
        """手动运行任务"""
        try:
            task = next((t for t in self.tasks if t.name == task_name), None)
            if task:
                await task.func()
                logger.info(f"手动执行任务 {task_name} 成功")
                return True
            else:
                logger.error(f"未找到任务 {task_name}")
                return False
                
        except Exception as e:
            logger.error(f"手动执行任务 {task_name} 失败: {e}")
            return False

# 全局调度器实例
task_scheduler = TaskScheduler()