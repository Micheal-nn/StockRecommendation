"""
数据库连接和初始化
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import logging
from typing import Generator
from pathlib import Path

from .models import Base
from ..config.settings import config

logger = logging.getLogger(__name__)

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """初始化数据库引擎"""
        try:
            # 确保数据目录存在
            db_path = Path(config.database.url.replace('sqlite:///', ''))
            db_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 创建引擎
            self.engine = create_engine(
                config.database.url,
                echo=config.database.echo,
                poolclass=StaticPool,
                connect_args={"check_same_thread": False} if "sqlite" in config.database.url else {}
            )
            
            # 创建会话工厂
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info("数据库引擎初始化成功")
            
        except Exception as e:
            logger.error(f"数据库引擎初始化失败: {e}")
            raise
    
    def create_tables(self):
        """创建所有表"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("数据库表创建成功")
        except Exception as e:
            logger.error(f"数据库表创建失败: {e}")
            raise
    
    def drop_tables(self):
        """删除所有表"""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.info("数据库表删除成功")
        except Exception as e:
            logger.error(f"数据库表删除失败: {e}")
            raise
    
    def get_session(self):
        """获取数据库会话"""
        return self.SessionLocal()
    
    def init_database(self):
        """初始化数据库"""
        try:
            self.create_tables()
            self._seed_data()
            logger.info("数据库初始化完成")
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            raise
    
    def _seed_data(self):
        """初始化种子数据"""
        try:
            from .models import Strategy
            
            db = self.get_session()
            try:
                # 检查是否已有策略数据
                if db.query(Strategy).count() == 0:
                    # 创建默认策略
                    default_strategies = [
                        {
                            'name': '价值投资策略',
                            'description': '基于低PE、低PB的价值投资选股策略',
                            'strategy_type': '基本面',
                            'parameters': '{"pe_max": 15, "pb_max": 2, "roe_min": 10}',
                            'conditions': 'PE < 15 AND PB < 2 AND ROE > 10%'
                        },
                        {
                            'name': '成长投资策略',
                            'description': '基于高增长、高ROE的成长股选股策略',
                            'strategy_type': '基本面',
                            'parameters': '{"revenue_growth_min": 20, "profit_growth_min": 20, "roe_min": 15}',
                            'conditions': '营收增长 > 20% AND 利润增长 > 20% AND ROE > 15%'
                        },
                        {
                            'name': '技术突破策略',
                            'description': '基于技术指标突破的选股策略',
                            'strategy_type': '技术',
                            'parameters': '{"rsi_min": 30, "rsi_max": 70, "macd_bullish": true}',
                            'conditions': 'RSI 30-70 AND MACD金叉'
                        },
                        {
                            'name': '资金流向策略',
                            'description': '基于主力资金流入的选股策略',
                            'strategy_type': '资金',
                            'parameters': '{"net_inflow_min": 10000000, "turnover_min": 3}',
                            'conditions': '主力净流入 > 1000万 AND 换手率 > 3%'
                        }
                    ]
                    
                    for strategy_data in default_strategies:
                        strategy = Strategy(**strategy_data)
                        db.add(strategy)
                    
                    db.commit()
                    logger.info(f"创建了 {len(default_strategies)} 个默认策略")
            finally:
                db.close()
                    
        except Exception as e:
            logger.error(f"种子数据初始化失败: {e}")
            raise

# 延迟数据库管理器实例化
db_manager = None

def get_db_manager():
    """获取数据库管理器实例（延迟加载）"""
    global db_manager
    if db_manager is None:
        db_manager = DatabaseManager()
    return db_manager

# 导出便捷函数
def get_db():
    """获取数据库会话的便捷函数"""
    return get_db_manager().get_session()

def init_database():
    """初始化数据库的便捷函数"""
    return get_db_manager().init_database()

def create_tables():
    """创建表的便捷函数"""
    return get_db_manager().create_tables()
