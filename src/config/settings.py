"""
数据源配置和基础设置
"""
from typing import Dict, Any, Optional
import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

@dataclass
class DataSourceConfig:
    """数据源配置"""
    primary: str = "akshare"
    backup: str = "adata"
    timeout: int = 30
    retry_times: int = 3
    retry_delay: int = 1

@dataclass
class DatabaseConfig:
    """数据库配置"""
    url: str = "sqlite:///./data/stock_recommendation.db"
    echo: bool = False
    pool_size: int = 5
    max_overflow: int = 10

@dataclass
class APIConfig:
    """API配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    reload: bool = False

@dataclass
class EmailConfig:
    """邮件配置"""
    smtp_server: str = "smtp.qq.com"
    smtp_port: int = 587
    username: str = ""
    password: str = ""
    to_addr: str = ""

@dataclass
class SchedulerConfig:
    """调度配置"""
    enabled: bool = True
    daily_push_time: str = "09:00"
    data_update_time: str = "18:00"

@dataclass
class RiskConfig:
    """风控配置"""
    max_position_size: float = 0.1  # 单只股票最大仓位
    max_sectors: int = 5  # 最大行业数量
    min_liquidity: float = 1000000  # 最小流动性（元）
    max_pe_ratio: float = 100  # 最大PE比率

class Config:
    """全局配置类"""
    
    def __init__(self):
        # 基础路径
        self.base_dir = Path(__file__).parent.parent.parent
        self.data_dir = self.base_dir / "data"
        self.logs_dir = self.base_dir / "logs"
        
        # 确保目录存在
        self.data_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        
        # 各模块配置
        self.data_source = DataSourceConfig(
            primary=os.getenv("DATA_SOURCE", "akshare"),
            backup=os.getenv("BACKUP_DATA_SOURCE", "adata"),
            timeout=int(os.getenv("DATA_TIMEOUT", "30")),
            retry_times=int(os.getenv("RETRY_TIMES", "3")),
            retry_delay=int(os.getenv("RETRY_DELAY", "1"))
        )
        
        self.database = DatabaseConfig(
            url=os.getenv("DATABASE_URL", "sqlite:///./data/stock_recommendation.db"),
            echo=os.getenv("DB_ECHO", "false").lower() == "true",
            pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10"))
        )
        
        self.api = APIConfig(
            host=os.getenv("API_HOST", "0.0.0.0"),
            port=int(os.getenv("API_PORT", "8000")),
            debug=os.getenv("DEBUG", "false").lower() == "true",
            reload=os.getenv("RELOAD", "false").lower() == "true"
        )
        
        self.email = EmailConfig(
            smtp_server=os.getenv("EMAIL_SMTP_SERVER", "smtp.qq.com"),
            smtp_port=int(os.getenv("EMAIL_SMTP_PORT", "587")),
            username=os.getenv("EMAIL_USERNAME", ""),
            password=os.getenv("EMAIL_PASSWORD", ""),
            to_addr=os.getenv("EMAIL_TO", "")
        )
        
        self.scheduler = SchedulerConfig(
            enabled=os.getenv("SCHEDULER_ENABLED", "true").lower() == "true",
            daily_push_time=os.getenv("DAILY_PUSH_TIME", "09:00"),
            data_update_time=os.getenv("DATA_UPDATE_TIME", "18:00")
        )
        
        self.risk = RiskConfig(
            max_position_size=float(os.getenv("MAX_POSITION_SIZE", "0.1")),
            max_sectors=int(os.getenv("MAX_SECTORS", "5")),
            min_liquidity=float(os.getenv("MIN_LIQUIDITY", "1000000")),
            max_pe_ratio=float(os.getenv("MAX_PE_RATIO", "100"))
        )
        
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.log_file = self.logs_dir / "stock_recommendation.log"
    
    def get_data_source_config(self, source: str) -> Dict[str, Any]:
        """获取特定数据源的配置"""
        configs = {
            "akshare": {
                "enabled": True,
                "priority": 1,
                "rate_limit": 100,  # 每分钟请求次数
                "timeout": self.data_source.timeout
            },
            "adata": {
                "enabled": True,
                "priority": 2,
                "rate_limit": 200,
                "timeout": self.data_source.timeout
            },
            "yfinance": {
                "enabled": False,  # 仅用于国际市场
                "priority": 3,
                "rate_limit": 50,
                "timeout": 30
            }
        }
        return configs.get(source, {})
    
    def is_data_source_available(self, source: str) -> bool:
        """检查数据源是否可用"""
        config = self.get_data_source_config(source)
        return config.get("enabled", False)

# 全局配置实例
config = Config()