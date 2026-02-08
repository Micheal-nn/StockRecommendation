import akshare as ak
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class DataSource(ABC):
    """数据源抽象基类"""
    
    @abstractmethod
    def get_stock_list(self) -> pd.DataFrame:
        """获取股票列表"""
        pass
    
    @abstractmethod
    def get_stock_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """获取股票历史数据"""
        pass
    
    @abstractmethod
    def get_stock_fundamentals(self, symbol: str) -> Dict:
        """获取股票基本面数据"""
        pass
    
    @abstractmethod
    def get_etf_list(self) -> pd.DataFrame:
        """获取ETF列表"""
        pass
    
    @abstractmethod
    def get_etf_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """获取ETF历史数据"""
        pass

class AkShareDataSource(DataSource):
    """AkShare数据源实现"""
    
    def __init__(self):
        self.name = "akshare"
    
    def get_stock_list(self) -> pd.DataFrame:
        """获取A股股票列表"""
        try:
            # 获取A股实时行情数据
            df = ak.stock_zh_a_spot_em()
            return df
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return pd.DataFrame()
    
    def get_stock_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """获取股票历史数据"""
        try:
            # 计算开始日期
            end_date = datetime.now()
            if period == "1y":
                start_date = end_date - timedelta(days=365)
            elif period == "6m":
                start_date = end_date - timedelta(days=180)
            elif period == "3m":
                start_date = end_date - timedelta(days=90)
            else:
                start_date = end_date - timedelta(days=365)
            
            # 获取历史数据
            df = ak.stock_zh_a_hist(symbol=symbol, 
                                   start_date=start_date.strftime("%Y%m%d"),
                                   end_date=end_date.strftime("%Y%m%d"))
            return df
        except Exception as e:
            logger.error(f"获取股票{symbol}数据失败: {e}")
            return pd.DataFrame()
    
    def get_stock_fundamentals(self, symbol: str) -> Dict:
        """获取股票基本面数据"""
        try:
            fundamentals = {}
            
            # 获取财务指标
            financial_indicator = ak.stock_financial_analysis_indicator(symbol=symbol)
            if not financial_indicator.empty:
                latest = financial_indicator.iloc[-1]
                fundamentals['pe'] = latest.get('pe', 0)
                fundamentals['pb'] = latest.get('pb', 0)
                fundamentals['roe'] = latest.get('roe', 0)
                fundamentals['dividend_yield'] = latest.get('dividend_yield', 0)
            
            # 获取行业信息
            stock_info = ak.stock_individual_info_em(symbol=symbol)
            if not stock_info.empty:
                fundamentals['industry'] = stock_info.get('industry', '')
                fundamentals['market_cap'] = stock_info.get('total_market_cap', 0)
            
            return fundamentals
        except Exception as e:
            logger.error(f"获取股票{symbol}基本面数据失败: {e}")
            return {}
    
    def get_etf_list(self) -> pd.DataFrame:
        """获取ETF列表"""
        try:
            df = ak.fund_etf_spot_em()
            return df
        except Exception as e:
            logger.error(f"获取ETF列表失败: {e}")
            return pd.DataFrame()
    
    def get_etf_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """获取ETF历史数据"""
        try:
            end_date = datetime.now()
            if period == "1y":
                start_date = end_date - timedelta(days=365)
            elif period == "6m":
                start_date = end_date - timedelta(days=180)
            elif period == "3m":
                start_date = end_date - timedelta(days=90)
            else:
                start_date = end_date - timedelta(days=365)
            
            df = ak.fund_etf_hist_em(symbol=symbol,
                                    start_date=start_date.strftime("%Y%m%d"),
                                    end_date=end_date.strftime("%Y%m%d"))
            return df
        except Exception as e:
            logger.error(f"获取ETF{symbol}数据失败: {e}")
            return pd.DataFrame()

class YFinanceDataSource(DataSource):
    """Yahoo Finance数据源实现（作为备选）"""
    
    def __init__(self):
        self.name = "yfinance"
    
    def get_stock_list(self) -> pd.DataFrame:
        """获取股票列表（适用于港股/美股）"""
        # Yahoo Finance不提供直接的A股列表，这里作为示例
        return pd.DataFrame()
    
    def get_stock_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """获取股票历史数据"""
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period)
            return df
        except Exception as e:
            logger.error(f"获取股票{symbol}数据失败: {e}")
            return pd.DataFrame()
    
    def get_stock_fundamentals(self, symbol: str) -> Dict:
        """获取股票基本面数据"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                'pe': info.get('trailingPE', 0),
                'pb': info.get('priceToBook', 0),
                'roe': info.get('returnOnEquity', 0),
                'dividend_yield': info.get('dividendYield', 0),
                'market_cap': info.get('marketCap', 0)
            }
        except Exception as e:
            logger.error(f"获取股票{symbol}基本面数据失败: {e}")
            return {}
    
    def get_etf_list(self) -> pd.DataFrame:
        """获取ETF列表"""
        return pd.DataFrame()
    
    def get_etf_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """获取ETF历史数据"""
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period)
            return df
        except Exception as e:
            logger.error(f"获取ETF{symbol}数据失败: {e}")
            return pd.DataFrame()

class DataManager:
    """数据管理器"""
    
    def __init__(self, data_source: DataSource):
        self.data_source = data_source
    
    def get_stock_universe(self) -> pd.DataFrame:
        """获取股票池"""
        return self.data_source.get_stock_list()
    
    def get_etf_universe(self) -> pd.DataFrame:
        """获取ETF池"""
        return self.data_source.get_etf_list()
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        if df.empty:
            return df
        
        # 移动平均线
        df['MA5'] = df['close'].rolling(window=5).mean()
        df['MA10'] = df['close'].rolling(window=10).mean()
        df['MA20'] = df['close'].rolling(window=20).mean()
        df['MA60'] = df['close'].rolling(window=60).mean()
        
        # 涨跌幅
        df['pct_change'] = df['close'].pct_change()
        df['return_5d'] = df['close'].pct_change(5)
        df['return_10d'] = df['close'].pct_change(10)
        df['return_20d'] = df['close'].pct_change(20)
        
        # 成交量变化
        df['volume_ma3'] = df['volume'].rolling(window=3).mean()
        df['volume_change'] = (df['volume'] - df['volume_ma3']) / df['volume_ma3']
        
        # 波动率
        df['volatility_20d'] = df['pct_change'].rolling(window=20).std() * np.sqrt(252)
        
        return df