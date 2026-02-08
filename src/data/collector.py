"""
数据采集模块 - 基于AKShare的股票数据采集器
"""
import asyncio
import logging
from datetime import datetime, date
from typing import Dict, List, Optional, Union
import pandas as pd
from abc import ABC, abstractmethod

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    print("Warning: AKShare not installed. Install with: pip install akshare")

from ..config.settings import config

logger = logging.getLogger(__name__)

class BaseDataSource(ABC):
    """数据源基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.config = config.get_data_source_config(name)
        self.last_request_time = None
    
    @abstractmethod
    async def get_stock_list(self) -> pd.DataFrame:
        """获取股票列表"""
        pass
    
    @abstractmethod
    async def get_real_time_quote(self, stock_codes: List[str]) -> pd.DataFrame:
        """获取实时行情"""
        pass
    
    @abstractmethod
    async def get_historical_data(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取历史数据"""
        pass
    
    @abstractmethod
    async def get_financial_data(self, stock_code: str) -> Dict:
        """获取财务数据"""
        pass

class AKShareDataSource(BaseDataSource):
    """AKShare数据源实现"""
    
    def __init__(self):
        super().__init__("akshare")
        if not AKSHARE_AVAILABLE:
            raise ImportError("AKShare is required but not installed")
    
    async def get_stock_list(self) -> pd.DataFrame:
        """获取A股股票列表"""
        try:
            # 获取沪深A股实时行情数据
            df = await asyncio.get_event_loop().run_in_executor(
                None, ak.stock_zh_a_spot_em
            )
            
            # 清理和标准化数据
            df = df[['代码', '名称', '最新价', '涨跌幅', '涨跌额', '成交量', '成交额', 
                    '振幅', '最高', '最低', '今开', '昨收', '量比', '换手率', 
                    '市盈率-动态', '市净率']]
            
            df.columns = ['code', 'name', 'price', 'change_pct', 'change_amount', 
                         'volume', 'amount', 'amplitude', 'high', 'low', 'open', 
                         'pre_close', 'volume_ratio', 'turnover', 'pe_ttm', 'pb']
            
            # 过滤掉ST股票和停牌股票
            df = df[~df['name'].str.contains('ST|退', na=False)]
            df = df[df['price'] > 0]
            
            logger.info(f"获取到 {len(df)} 只A股股票")
            return df
            
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            raise
    
    async def get_real_time_quote(self, stock_codes: List[str]) -> pd.DataFrame:
        """获取指定股票的实时行情"""
        try:
            quotes = []
            
            for code in stock_codes:
                try:
                    # 获取单只股票实时行情
                    quote_df = await asyncio.get_event_loop().run_in_executor(
                        None, ak.stock_zh_a_spot_em
                    )
                    
                    stock_data = quote_df[quote_df['代码'] == code]
                    if not stock_data.empty:
                        quotes.append(stock_data.iloc[0])
                        
                except Exception as e:
                    logger.warning(f"获取股票 {code} 实时行情失败: {e}")
                    continue
            
            if quotes:
                df = pd.DataFrame(quotes)
                df.columns = ['code', 'name', 'price', 'change_pct', 'change_amount', 
                             'volume', 'amount', 'amplitude', 'high', 'low', 'open', 
                             'pre_close', 'volume_ratio', 'turnover', 'pe_ttm', 'pb']
                return df
            else:
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"获取实时行情失败: {e}")
            raise
    
    async def get_historical_data(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取历史K线数据"""
        try:
            # 使用AKShare获取历史数据
            df = await asyncio.get_event_loop().run_in_executor(
                None, ak.stock_zh_a_hist, 
                stock_code, start_date, end_date, "daily"
            )
            
            if not df.empty:
                df.columns = ['date', 'open', 'close', 'high', 'low', 'volume', 'amount', 
                             'amplitude', 'change_pct', 'change_amount', 'turnover']
                df['date'] = pd.to_datetime(df['date'])
                df = df.set_index('date')
                
            return df
            
        except Exception as e:
            logger.error(f"获取股票 {stock_code} 历史数据失败: {e}")
            raise
    
    async def get_financial_data(self, stock_code: str) -> Dict:
        """获取财务指标数据"""
        try:
            financial_data = {}
            
            # 获取主要财务指标
            try:
                df = await asyncio.get_event_loop().run_in_executor(
                    None, ak.stock_financial_analysis_indicator, stock_code
                )
                if not df.empty:
                    latest = df.iloc[0]
                    financial_data.update({
                        'pe': latest.get('市盈率', 0),
                        'pb': latest.get('市净率', 0),
                        'roe': latest.get('净资产收益率', 0),
                        'roa': latest.get('总资产净利润率', 0),
                        'debt_ratio': latest.get('资产负债率', 0),
                        'current_ratio': latest.get('流动比率', 0),
                        'quick_ratio': latest.get('速动比率', 0),
                        'gross_margin': latest.get('销售毛利率', 0),
                        'net_margin': latest.get('销售净利率', 0)
                    })
            except Exception as e:
                logger.warning(f"获取股票 {stock_code} 财务指标失败: {e}")
            
            return financial_data
            
        except Exception as e:
            logger.error(f"获取财务数据失败: {e}")
            return {}
    
    async def get_market_overview(self) -> Dict:
        """获取市场概况"""
        try:
            overview = {}
            
            # 获取上证指数
            try:
                sz_df = await asyncio.get_event_loop().run_in_executor(
                    None, ak.stock_zh_index_spot_em, "上证指数"
                )
                if not sz_df.empty:
                    overview['sh_index'] = {
                        'code': '000001',
                        'name': '上证指数',
                        'price': sz_df.iloc[0].get('最新价', 0),
                        'change_pct': sz_df.iloc[0].get('涨跌幅', 0)
                    }
            except Exception as e:
                logger.warning(f"获取上证指数失败: {e}")
            
            # 获取深证成指
            try:
                sz_df = await asyncio.get_event_loop().run_in_executor(
                    None, ak.stock_zh_index_spot_em, "深证成指"
                )
                if not sz_df.empty:
                    overview['sz_index'] = {
                        'code': '399001',
                        'name': '深证成指', 
                        'price': sz_df.iloc[0].get('最新价', 0),
                        'change_pct': sz_df.iloc[0].get('涨跌幅', 0)
                    }
            except Exception as e:
                logger.warning(f"获取深证成指失败: {e}")
            
            return overview
            
        except Exception as e:
            logger.error(f"获取市场概况失败: {e}")
            return {}

class DataCollector:
    """数据采集器"""
    
    def __init__(self):
        self.primary_source = AKShareDataSource()
        self.sources = {
            "akshare": self.primary_source
        }
    
    async def get_stock_list(self, use_backup: bool = False) -> pd.DataFrame:
        """获取股票列表"""
        try:
            return await self.primary_source.get_stock_list()
        except Exception as e:
            logger.error(f"主数据源获取股票列表失败: {e}")
            if use_backup:
                # TODO: 实现备用数据源
                pass
            raise
    
    async def get_real_time_quotes(self, stock_codes: List[str] = None) -> pd.DataFrame:
        """获取实时行情"""
        try:
            if not stock_codes:
                # 获取所有股票的实时行情
                return await self.primary_source.get_stock_list()
            else:
                return await self.primary_source.get_real_time_quote(stock_codes)
        except Exception as e:
            logger.error(f"获取实时行情失败: {e}")
            raise
    
    async def get_historical_data(self, stock_code: str, days: int = 30) -> pd.DataFrame:
        """获取历史数据"""
        try:
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - pd.Timedelta(days=days)).strftime('%Y%m%d')
            
            return await self.primary_source.get_historical_data(
                stock_code, start_date, end_date
            )
        except Exception as e:
            logger.error(f"获取历史数据失败: {e}")
            raise
    
    async def get_financial_data(self, stock_code: str) -> Dict:
        """获取财务数据"""
        try:
            return await self.primary_source.get_financial_data(stock_code)
        except Exception as e:
            logger.error(f"获取财务数据失败: {e}")
            raise
    
    async def get_market_overview(self) -> Dict:
        """获取市场概况"""
        try:
            return await self.primary_source.get_market_overview()
        except Exception as e:
            logger.error(f"获取市场概况失败: {e}")
            raise

# 全局数据采集器实例
data_collector = DataCollector()