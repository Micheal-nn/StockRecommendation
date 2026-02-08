"""
股票分析策略模块
"""
import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import numpy as np
from dataclasses import dataclass

from ..data.database import get_db
from ..data.models import Stock, StockQuote, FinancialData, Strategy

logger = logging.getLogger(__name__)

@dataclass
class AnalysisResult:
    """分析结果数据类"""
    stock_code: str
    stock_name: str
    score: float
    signals: List[str]
    reasons: List[str]
    risk_level: str
    recommendation: str
    metrics: Dict[str, float]

class BaseStrategy(ABC):
    """策略基类"""
    
    def __init__(self, strategy_id: int, name: str, parameters: Dict[str, Any]):
        self.strategy_id = strategy_id
        self.name = name
        self.parameters = parameters
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    @abstractmethod
    async def analyze(self, stock_data: Dict) -> AnalysisResult:
        """分析单只股票"""
        pass
    
    @abstractmethod
    def get_required_data(self) -> List[str]:
        """获取策略所需的数据类型"""
        pass
    
    def _calculate_score(self, metrics: Dict[str, float]) -> float:
        """计算综合评分"""
        score = 0.0
        weights = self.parameters.get('weights', {})
        
        for metric, value in metrics.items():
            weight = weights.get(metric, 1.0)
            score += value * weight
        
        return min(100.0, max(0.0, score))
    
    def _get_risk_level(self, score: float, volatility: float = 0) -> str:
        """评估风险等级"""
        if score >= 80 and volatility < 0.3:
            return "低风险"
        elif score >= 60:
            return "中等风险"
        else:
            return "高风险"
    
    def _get_recommendation(self, score: float) -> str:
        """获取推荐等级"""
        if score >= 80:
            return "强烈推荐"
        elif score >= 70:
            return "推荐"
        elif score >= 60:
            return "中性"
        else:
            return "不推荐"

class ValueInvestmentStrategy(BaseStrategy):
    """价值投资策略"""
    
    def __init__(self, strategy_id: int, parameters: Dict[str, Any]):
        super().__init__(strategy_id, "价值投资策略", parameters)
        self.pe_max = parameters.get('pe_max', 15)
        self.pb_max = parameters.get('pb_max', 2)
        self.roe_min = parameters.get('roe_min', 10)
        self.debt_ratio_max = parameters.get('debt_ratio_max', 60)
    
    def get_required_data(self) -> List[str]:
        return ['financial_data', 'quote_data']
    
    async def analyze(self, stock_data: Dict) -> AnalysisResult:
        """价值投资分析"""
        stock_code = stock_data['stock_code']
        stock_name = stock_data.get('stock_name', '')
        financial = stock_data.get('financial_data', {})
        quote = stock_data.get('quote_data', {})
        
        signals = []
        reasons = []
        metrics = {}
        
        # PE分析
        pe = financial.get('pe_ratio', quote.get('pe_ratio', 0))
        if 0 < pe <= self.pe_max:
            signals.append("低PE")
            reasons.append(f"市盈率{pe:.1f}，低于{self.pe_max}，估值合理")
            metrics['pe_score'] = (self.pe_max - pe) / self.pe_max * 100
        else:
            metrics['pe_score'] = 0
        
        # PB分析
        pb = financial.get('pb_ratio', quote.get('pb_ratio', 0))
        if 0 < pb <= self.pb_max:
            signals.append("低PB")
            reasons.append(f"市净率{pb:.1f}，低于{self.pb_max}，安全边际高")
            metrics['pb_score'] = (self.pb_max - pb) / self.pb_max * 100
        else:
            metrics['pb_score'] = 0
        
        # ROE分析
        roe = financial.get('roe', 0)
        if roe >= self.roe_min:
            signals.append("高ROE")
            reasons.append(f"净资产收益率{roe:.1f}%，高于{self.roe_min}%，盈利能力强")
            metrics['roe_score'] = min(100, (roe - self.roe_min) / 10 * 100)
        else:
            metrics['roe_score'] = 0
        
        # 资产负债率分析
        debt_ratio = financial.get('debt_ratio', 0)
        if debt_ratio <= self.debt_ratio_max:
            signals.append("低负债")
            reasons.append(f"资产负债率{debt_ratio:.1f}%，财务稳健")
            metrics['debt_score'] = (self.debt_ratio_max - debt_ratio) / self.debt_ratio_max * 100
        else:
            metrics['debt_score'] = 0
        
        # 计算综合评分
        score = self._calculate_score(metrics)
        risk_level = self._get_risk_level(score)
        recommendation = self._get_recommendation(score)
        
        return AnalysisResult(
            stock_code=stock_code,
            stock_name=stock_name,
            score=score,
            signals=signals,
            reasons=reasons,
            risk_level=risk_level,
            recommendation=recommendation,
            metrics=metrics
        )

class GrowthInvestmentStrategy(BaseStrategy):
    """成长投资策略"""
    
    def __init__(self, strategy_id: int, parameters: Dict[str, Any]):
        super().__init__(strategy_id, "成长投资策略", parameters)
        self.revenue_growth_min = parameters.get('revenue_growth_min', 20)
        self.profit_growth_min = parameters.get('profit_growth_min', 20)
        self.roe_min = parameters.get('roe_min', 15)
        self.gross_margin_min = parameters.get('gross_margin_min', 20)
    
    def get_required_data(self) -> List[str]:
        return ['financial_data', 'historical_data']
    
    async def analyze(self, stock_data: Dict) -> AnalysisResult:
        """成长投资分析"""
        stock_code = stock_data['stock_code']
        stock_name = stock_data.get('stock_name', '')
        financial = stock_data.get('financial_data', {})
        
        signals = []
        reasons = []
        metrics = {}
        
        # 营收增长分析
        revenue_growth = financial.get('revenue_growth', 0)
        if revenue_growth >= self.revenue_growth_min:
            signals.append("高营收增长")
            reasons.append(f"营收增长率{revenue_growth:.1f}%，成长性良好")
            metrics['revenue_growth_score'] = min(100, revenue_growth / 30 * 100)
        else:
            metrics['revenue_growth_score'] = 0
        
        # 利润增长分析
        profit_growth = financial.get('profit_growth', 0)
        if profit_growth >= self.profit_growth_min:
            signals.append("高利润增长")
            reasons.append(f"利润增长率{profit_growth:.1f}%，盈利能力提升")
            metrics['profit_growth_score'] = min(100, profit_growth / 30 * 100)
        else:
            metrics['profit_growth_score'] = 0
        
        # ROE分析
        roe = financial.get('roe', 0)
        if roe >= self.roe_min:
            signals.append("高ROE")
            reasons.append(f"净资产收益率{roe:.1f}%，股东回报优秀")
            metrics['roe_score'] = min(100, roe / 20 * 100)
        else:
            metrics['roe_score'] = 0
        
        # 毛利率分析
        gross_margin = financial.get('gross_margin', 0)
        if gross_margin >= self.gross_margin_min:
            signals.append("高毛利率")
            reasons.append(f"毛利率{gross_margin:.1f}%，竞争力强")
            metrics['gross_margin_score'] = min(100, gross_margin / 50 * 100)
        else:
            metrics['gross_margin_score'] = 0
        
        # 计算综合评分
        score = self._calculate_score(metrics)
        risk_level = self._get_risk_level(score)
        recommendation = self._get_recommendation(score)
        
        return AnalysisResult(
            stock_code=stock_code,
            stock_name=stock_name,
            score=score,
            signals=signals,
            reasons=reasons,
            risk_level=risk_level,
            recommendation=recommendation,
            metrics=metrics
        )

class TechnicalAnalysisStrategy(BaseStrategy):
    """技术分析策略"""
    
    def __init__(self, strategy_id: int, parameters: Dict[str, Any]):
        super().__init__(strategy_id, "技术分析策略", parameters)
        self.rsi_min = parameters.get('rsi_min', 30)
        self.rsi_max = parameters.get('rsi_max', 70)
        self.ma_days = parameters.get('ma_days', [5, 10, 20])
        self.volume_threshold = parameters.get('volume_threshold', 1.5)
    
    def get_required_data(self) -> List[str]:
        return ['historical_data', 'quote_data']
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """计算RSI指标"""
        if len(prices) < period:
            return 50.0
        
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi.iloc[-1] if not rsi.empty else 50.0
    
    def _calculate_ma(self, prices: pd.Series, period: int) -> float:
        """计算移动平均线"""
        if len(prices) < period:
            return prices.iloc[-1]
        
        return prices.rolling(window=period).mean().iloc[-1]
    
    async def analyze(self, stock_data: Dict) -> AnalysisResult:
        """技术分析"""
        stock_code = stock_data['stock_code']
        stock_name = stock_data.get('stock_name', '')
        historical = stock_data.get('historical_data', pd.DataFrame())
        quote = stock_data.get('quote_data', {})
        
        signals = []
        reasons = []
        metrics = {}
        
        if historical.empty:
            # 如果没有历史数据，使用实时数据简单分析
            change_pct = quote.get('change_pct', 0)
            volume_ratio = quote.get('volume_ratio', 1)
            
            if change_pct > 0:
                signals.append("上涨趋势")
                reasons.append("当日股价上涨，表现强势")
                metrics['trend_score'] = min(100, abs(change_pct) * 10)
            
            if volume_ratio > self.volume_threshold:
                signals.append("放量")
                reasons.append(f"量比{volume_ratio:.1f}，成交活跃")
                metrics['volume_score'] = min(100, volume_ratio * 20)
            
        else:
            prices = historical['close']
            volumes = historical['volume']
            
            # RSI分析
            rsi = self._calculate_rsi(prices)
            if self.rsi_min <= rsi <= self.rsi_max:
                signals.append("RSI正常")
                reasons.append(f"RSI={rsi:.1f}，处于正常区间")
                metrics['rsi_score'] = 80
            else:
                metrics['rsi_score'] = 30
            
            # 均线分析
            current_price = prices.iloc[-1]
            ma_scores = []
            
            for period in self.ma_days:
                ma = self._calculate_ma(prices, period)
                if current_price > ma:
                    ma_scores.append(100)
                    signals.append(f"突破{period}日线")
                    reasons.append(f"股价站上{period}日均线，趋势向上")
                else:
                    ma_scores.append(50)
            
            metrics['ma_score'] = np.mean(ma_scores) if ma_scores else 50
            
            # 成交量分析
            avg_volume = volumes.mean()
            current_volume = volumes.iloc[-1]
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
            
            if volume_ratio > self.volume_threshold:
                signals.append("放量突破")
                reasons.append(f"成交量{volume_ratio:.1f}倍于平均，突破有效")
                metrics['volume_score'] = min(100, volume_ratio * 30)
            else:
                metrics['volume_score'] = 50
        
        # 计算综合评分
        score = self._calculate_score(metrics)
        risk_level = self._get_risk_level(score)
        recommendation = self._get_recommendation(score)
        
        return AnalysisResult(
            stock_code=stock_code,
            stock_name=stock_name,
            score=score,
            signals=signals,
            reasons=reasons,
            risk_level=risk_level,
            recommendation=recommendation,
            metrics=metrics
        )

class FundFlowStrategy(BaseStrategy):
    """资金流向策略"""
    
    def __init__(self, strategy_id: int, parameters: Dict[str, Any]):
        super().__init__(strategy_id, "资金流向策略", parameters)
        self.net_inflow_min = parameters.get('net_inflow_min', 10000000)  # 1000万
        self.turnover_min = parameters.get('turnover_min', 3)
        self.main_force_ratio_min = parameters.get('main_force_ratio_min', 0.3)
    
    def get_required_data(self) -> List[str]:
        return ['quote_data', 'fund_flow_data']
    
    async def analyze(self, stock_data: Dict) -> AnalysisResult:
        """资金流向分析"""
        stock_code = stock_data['stock_code']
        stock_name = stock_data.get('stock_name', '')
        quote = stock_data.get('quote_data', {})
        fund_flow = stock_data.get('fund_flow_data', {})
        
        signals = []
        reasons = []
        metrics = {}
        
        # 主力净流入分析
        net_inflow = fund_flow.get('main_net_inflow', 0)
        if net_inflow >= self.net_inflow_min:
            signals.append("主力流入")
            reasons.append(f"主力净流入{net_inflow/10000:.0f}万元，资金关注度高")
            metrics['inflow_score'] = min(100, net_inflow / self.net_inflow_min * 50)
        else:
            metrics['inflow_score'] = 0
        
        # 换手率分析
        turnover = quote.get('turnover', 0)
        if turnover >= self.turnover_min:
            signals.append("换手充分")
            reasons.append(f"换手率{turnover:.1f}%，流动性良好")
            metrics['turnover_score'] = min(100, turnover / 10 * 100)
        else:
            metrics['turnover_score'] = 0
        
        # 主力占比分析
        main_ratio = fund_flow.get('main_force_ratio', 0)
        if main_ratio >= self.main_force_ratio_min:
            signals.append("主力主导")
            reasons.append(f"主力资金占比{main_ratio:.1%}，机构看好")
            metrics['main_ratio_score'] = min(100, main_ratio * 200)
        else:
            metrics['main_ratio_score'] = 0
        
        # 价格表现分析
        change_pct = quote.get('change_pct', 0)
        if change_pct > 0:
            signals.append("价格上涨")
            reasons.append(f"当日上涨{change_pct:.1f}%，表现强势")
            metrics['price_score'] = min(100, change_pct * 10)
        else:
            metrics['price_score'] = max(0, 50 + change_pct * 5)
        
        # 计算综合评分
        score = self._calculate_score(metrics)
        risk_level = self._get_risk_level(score)
        recommendation = self._get_recommendation(score)
        
        return AnalysisResult(
            stock_code=stock_code,
            stock_name=stock_name,
            score=score,
            signals=signals,
            reasons=reasons,
            risk_level=risk_level,
            recommendation=recommendation,
            metrics=metrics
        )

class StrategyManager:
    """策略管理器"""
    
    def __init__(self):
        self.strategies = {}
        self._load_strategies()
    
    def _load_strategies(self):
        """加载策略配置"""
        try:
            self.logger = logging.getLogger(__name__)
            
            db = get_db()
            try:
                strategy_list = db.query(Strategy).filter(Strategy.is_active == True).all()
                
                loaded_count = 0
                for strategy in strategy_list:
                    params = strategy.parameters or "{}"
                    if isinstance(params, str):
                        import json
                        params = json.loads(params)
                    
                    strategy_instance = self._create_strategy(strategy.id, strategy.strategy_type, params)
                    if strategy_instance:
                        self.strategies[strategy.id] = strategy_instance
                        loaded_count += 1
                
                self.logger.info(f"加载了 {loaded_count} 个策略")
            finally:
                db.close()

        except Exception as e:
            self.logger.error(f"加载策略失败: {e}")
    
    def _create_strategy(self, strategy_id: int, strategy_type: str, parameters: Dict) -> Optional[BaseStrategy]:
        """创建策略实例"""
        strategy_classes = {
            '基本面': ValueInvestmentStrategy,
            '成长': GrowthInvestmentStrategy,
            '技术': TechnicalAnalysisStrategy,
            '资金': FundFlowStrategy
        }
        
        strategy_class = strategy_classes.get(strategy_type)
        if strategy_class:
            try:
                return strategy_class(strategy_id, parameters)
            except Exception as e:
                logger.error(f"创建策略 {strategy_type} 失败: {e}")
                return None
        
        logger.warning(f"未知的策略类型: {strategy_type}")
        return None
    
    async def analyze_stock(self, stock_code: str, strategy_ids: List[int] = None) -> List[AnalysisResult]:
        """分析单只股票"""
        if strategy_ids is None:
            strategy_ids = list(self.strategies.keys())
        
        results = []
        stock_data = await self._prepare_stock_data(stock_code, strategy_ids)
        
        for strategy_id in strategy_ids:
            strategy = self.strategies.get(strategy_id)
            if strategy and stock_data:
                try:
                    result = await strategy.analyze(stock_data)
                    results.append(result)
                except Exception as e:
                    logger.error(f"策略 {strategy.name} 分析股票 {stock_code} 失败: {e}")
        
        return results
    
    async def analyze_market(self, strategy_ids: List[int] = None, limit: int = 50) -> Dict[int, List[AnalysisResult]]:
        """分析整个市场"""
        if strategy_ids is None:
            strategy_ids = list(self.strategies.keys())
        
        market_results = {}
        
        # 获取股票列表
        from ..data.collector import data_collector
        stock_list = await data_collector.get_stock_list()
        
        if not stock_list.empty:
            stocks = stock_list.head(limit)['code'].tolist()
            
            for stock_code in stocks:
                try:
                    results = await self.analyze_stock(stock_code, strategy_ids)
                    if results:
                        market_results[stock_code] = results
                except Exception as e:
                    logger.error(f"分析股票 {stock_code} 失败: {e}")
                    continue
        
        return market_results
    
    async def _prepare_stock_data(self, stock_code: str, strategy_ids: List[int]) -> Dict:
        """准备股票分析数据"""
        stock_data = {'stock_code': stock_code}
        
        # 收集所有需要的数据类型
        required_data_types = set()
        for strategy_id in strategy_ids:
            strategy = self.strategies.get(strategy_id)
            if strategy:
                required_data_types.update(strategy.get_required_data())
        
        # 获取股票基本信息
        with get_db() as db:
            stock = db.query(Stock).filter(Stock.code == stock_code).first()
            if stock:
                stock_data['stock_name'] = stock.name
                stock_data['market'] = stock.market
        
        # 根据需求获取数据
        from ..data.collector import data_collector
        
        if 'quote_data' in required_data_types:
            try:
                quotes = await data_collector.get_real_time_quotes([stock_code])
                if not quotes.empty:
                    stock_data['quote_data'] = quotes.iloc[0].to_dict()
            except Exception as e:
                logger.warning(f"获取股票 {stock_code} 实时行情失败: {e}")
        
        if 'historical_data' in required_data_types:
            try:
                hist_data = await data_collector.get_historical_data(stock_code)
                stock_data['historical_data'] = hist_data
            except Exception as e:
                logger.warning(f"获取股票 {stock_code} 历史数据失败: {e}")
        
        if 'financial_data' in required_data_types:
            try:
                financial = await data_collector.get_financial_data(stock_code)
                stock_data['financial_data'] = financial
            except Exception as e:
                logger.warning(f"获取股票 {stock_code} 财务数据失败: {e}")
        
        if 'fund_flow_data' in required_data_types:
            # TODO: 实现资金流向数据获取
            stock_data['fund_flow_data'] = {}
        
        return stock_data

# 全局策略管理器实例
strategy_manager = StrategyManager()