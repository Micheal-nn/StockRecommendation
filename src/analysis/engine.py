"""
股票推荐引擎
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import json

from .strategies import AnalysisResult, strategy_manager
from ..data.database import get_db
from ..data.models import Stock, Recommendation, Strategy
from ..config.settings import config

logger = logging.getLogger(__name__)

@dataclass
class RecommendationItem:
    """推荐项目"""
    stock_code: str
    stock_name: str
    strategy_id: int
    strategy_name: str
    score: float
    recommendation: str
    risk_level: str
    signals: List[str]
    reasons: List[str]
    recommend_price: float
    target_price: Optional[float]
    stop_loss_price: Optional[float]
    position_size: float

class RecommendationEngine:
    """推荐引擎"""
    
    def __init__(self):
        self.max_recommendations = 20  # 每日最大推荐数量
        self.min_score = 60  # 最低推荐分数
        self.max_position_size = config.risk.max_position_size
        self.min_liquidity = config.risk.min_liquidity
    
    async def generate_daily_recommendations(self, strategy_ids: List[int] = None) -> List[RecommendationItem]:
        """生成每日推荐"""
        try:
            # 分析市场
            market_results = await strategy_manager.analyze_market(strategy_ids, limit=100)
            
            # 筛选推荐
            recommendations = []
            for stock_code, results in market_results.items():
                # 取最高分的策略结果
                if results:
                    best_result = max(results, key=lambda x: x.score)
                    
                    # 过滤条件
                    if (best_result.score >= self.min_score and 
                        await self._check_liquidity(stock_code) and
                        await self._check_risk_limits(stock_code)):
                        
                        recommendation = await self._create_recommendation(
                            stock_code, best_result
                        )
                        if recommendation:
                            recommendations.append(recommendation)
            
            # 排序并限制数量
            recommendations.sort(key=lambda x: x.score, reverse=True)
            return recommendations[:self.max_recommendations]
            
        except Exception as e:
            logger.error(f"生成每日推荐失败: {e}")
            return []
    
    async def _check_liquidity(self, stock_code: str) -> bool:
        """检查流动性"""
        try:
            from ..data.database import data_collector
            quotes = await data_collector.get_real_time_quotes([stock_code])
            
            if not quotes.empty:
                amount = quotes.iloc[0].get('amount', 0)
                return amount >= self.min_liquidity
            
            return False
            
        except Exception as e:
            logger.warning(f"检查股票 {stock_code} 流动性失败: {e}")
            return False
    
    async def _check_risk_limits(self, stock_code: str) -> bool:
        """检查风控限制"""
        try:
            with get_db() as db:
                # 检查是否已有推荐
                existing = db.query(Recommendation).filter(
                    Recommendation.stock_code == stock_code,
                    Recommendation.status == 'active',
                    Recommendation.recommend_date >= datetime.now().date() - timedelta(days=7)
                ).first()
                
                if existing:
                    return False
                
                # 检查行业集中度
                stock = db.query(Stock).filter(Stock.code == stock_code).first()
                if stock and stock.industry:
                    active_count = db.query(Recommendation.id).join(Stock).filter(
                        Recommendation.status == 'active',
                        Stock.industry == stock.industry,
                        Recommendation.recommend_date >= datetime.now().date()
                    ).count()
                    
                    return active_count < 3  # 同行业最多3只
                
                return True
                
        except Exception as e:
            logger.warning(f"检查股票 {stock_code} 风控限制失败: {e}")
            return True  # 如果检查失败，默认通过
    
    async def _create_recommendation(self, stock_code: str, analysis: AnalysisResult) -> Optional[RecommendationItem]:
        """创建推荐项目"""
        try:
            # 获取策略信息
            with get_db() as db:
                strategy = db.query(Strategy).filter(Strategy.id == analysis.stock_code).first()
                strategy_name = strategy.name if strategy else "未知策略"
            
            # 计算价格目标
            from ..data.database import data_collector
            quotes = await data_collector.get_real_time_quotes([stock_code])
            
            if quotes.empty:
                return None
            
            current_price = quotes.iloc[0].get('price', 0)
            if current_price <= 0:
                return None
            
            # 根据推荐等级计算目标价格和止损价格
            if analysis.score >= 80:
                target_price = current_price * 1.2  # 20%涨幅
                stop_loss_price = current_price * 0.9  # 10%止损
            elif analysis.score >= 70:
                target_price = current_price * 1.15  # 15%涨幅
                stop_loss_price = current_price * 0.92  # 8%止损
            else:
                target_price = current_price * 1.1  # 10%涨幅
                stop_loss_price = current_price * 0.95  # 5%止损
            
            # 计算建议仓位
            position_size = min(self.max_position_size, analysis.score / 1000)  # 最高10%
            
            return RecommendationItem(
                stock_code=analysis.stock_code,
                stock_name=analysis.stock_name,
                strategy_id=analysis.stock_code,
                strategy_name=strategy_name,
                score=analysis.score,
                recommendation=analysis.recommendation,
                risk_level=analysis.risk_level,
                signals=analysis.signals,
                reasons=analysis.reasons,
                recommend_price=current_price,
                target_price=target_price,
                stop_loss_price=stop_loss_price,
                position_size=position_size
            )
            
        except Exception as e:
            logger.error(f"创建推荐项目失败: {e}")
            return None
    
    async def save_recommendations(self, recommendations: List[RecommendationItem]) -> bool:
        """保存推荐到数据库"""
        try:
            with get_db() as db:
                for item in recommendations:
                    # 检查是否已存在相同推荐
                    existing = db.query(Recommendation).filter(
                        Recommendation.stock_code == item.stock_code,
                        Recommendation.strategy_id == item.strategy_id,
                        Recommendation.recommend_date >= datetime.now().date()
                    ).first()
                    
                    if existing:
                        continue
                    
                    # 创建推荐记录
                    recommendation = Recommendation(
                        stock_code=item.stock_code,
                        strategy_id=item.strategy_id,
                        recommend_date=datetime.now(),
                        recommend_price=item.recommend_price,
                        target_price=item.target_price,
                        stop_loss_price=item.stop_loss_price,
                        position_size=item.position_size,
                        score=item.score,
                        reason='\n'.join(item.reasons),
                        technical_signals=json.dumps(item.signals, ensure_ascii=False),
                        fundamental_signals='',
                        status='active'
                    )
                    
                    db.add(recommendation)
                
                db.commit()
                logger.info(f"保存了 {len(recommendations)} 条推荐记录")
                return True
                
        except Exception as e:
            logger.error(f"保存推荐失败: {e}")
            return False
    
    async def get_active_recommendations(self, limit: int = 50) -> List[RecommendationItem]:
        """获取活跃推荐"""
        try:
            with get_db() as db:
                recommendations = db.query(Recommendation).join(Stock).filter(
                    Recommendation.status == 'active',
                    Recommendation.recommend_date >= datetime.now().date() - timedelta(days=30)
                ).order_by(Recommendation.score.desc()).limit(limit).all()
                
                items = []
                for rec in recommendations:
                    # 获取策略名称
                    strategy = db.query(Strategy).filter(Strategy.id == rec.strategy_id).first()
                    
                    # 解析技术信号
                    try:
                        signals = json.loads(rec.technical_signals) if rec.technical_signals else []
                    except:
                        signals = []
                    
                    items.append(RecommendationItem(
                        stock_code=rec.stock_code,
                        stock_name=rec.stock.name if rec.stock else '',
                        strategy_id=rec.strategy_id,
                        strategy_name=strategy.name if strategy else '',
                        score=rec.score,
                        recommendation=self._get_recommendation_from_score(rec.score),
                        risk_level=self._get_risk_level_from_score(rec.score),
                        signals=signals,
                        reasons=rec.reason.split('\n') if rec.reason else [],
                        recommend_price=rec.recommend_price,
                        target_price=rec.target_price,
                        stop_loss_price=rec.stop_loss_price,
                        position_size=rec.position_size
                    ))
                
                return items
                
        except Exception as e:
            logger.error(f"获取活跃推荐失败: {e}")
            return []
    
    def _get_recommendation_from_score(self, score: float) -> str:
        """根据分数获取推荐等级"""
        if score >= 80:
            return "强烈推荐"
        elif score >= 70:
            return "推荐"
        elif score >= 60:
            return "中性"
        else:
            return "不推荐"
    
    def _get_risk_level_from_score(self, score: float) -> str:
        """根据分数获取风险等级"""
        if score >= 80:
            return "低风险"
        elif score >= 60:
            return "中等风险"
        else:
            return "高风险"
    
    async def update_recommendation_status(self, recommendation_id: int, status: str, 
                                         close_price: float = None) -> bool:
        """更新推荐状态"""
        try:
            with get_db() as db:
                recommendation = db.query(Recommendation).filter(
                    Recommendation.id == recommendation_id
                ).first()
                
                if recommendation:
                    recommendation.status = status
                    if close_price:
                        recommendation.close_price = close_price
                        recommendation.close_date = datetime.now()
                        
                        # 计算盈亏
                        if recommendation.recommend_price:
                            profit_loss = close_price - recommendation.recommend_price
                            recommendation.profit_loss = profit_loss
                            recommendation.profit_loss_pct = profit_loss / recommendation.recommend_price * 100
                    
                    db.commit()
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"更新推荐状态失败: {e}")
            return False
    
    async def generate_recommendation_report(self, recommendations: List[RecommendationItem]) -> str:
        """生成推荐报告"""
        if not recommendations:
            return "今日暂无推荐"
        
        report_lines = [
            f"📊 股票推荐报告 ({datetime.now().strftime('%Y-%m-%d')})",
            "=" * 50,
            ""
        ]
        
        # 按推荐等级分组
        strong_recs = [r for r in recommendations if r.score >= 80]
        normal_recs = [r for r in recommendations if 70 <= r.score < 80]
        
        if strong_recs:
            report_lines.append("🔥 强烈推荐:")
            for i, rec in enumerate(strong_recs, 1):
                report_lines.extend(self._format_recommendation(rec, i))
            report_lines.append("")
        
        if normal_recs:
            report_lines.append("⭐ 推荐:")
            for i, rec in enumerate(normal_recs, len(strong_recs) + 1):
                report_lines.extend(self._format_recommendation(rec, i))
            report_lines.append("")
        
        # 风险提示
        report_lines.extend([
            "⚠️ 风险提示:",
            "• 投资有风险，入市需谨慎",
            "• 建议分散投资，控制单一标的仓位",
            "• 请及时止盈止损，控制风险",
            "• 本推荐仅供参考，不构成投资建议"
        ])
        
        return '\n'.join(report_lines)
    
    def _format_recommendation(self, rec: RecommendationItem, index: int) -> List[str]:
        """格式化推荐信息"""
        lines = [
            f"{index}. {rec.stock_name}({rec.stock_code})",
            f"   推荐价格: ¥{rec.recommend_price:.2f}",
            f"   目标价格: ¥{rec.target_price:.2f}",
            f"   止损价格: ¥{rec.stop_loss_price:.2f}",
            f"   建议仓位: {rec.position_size:.1%}",
            f"   推荐理由: {'; '.join(rec.reasons[:2])}",
            f"   技术信号: {'; '.join(rec.signals[:2])}",
            f"   风险等级: {rec.risk_level}",
            ""
        ]
        return lines

# 全局推荐引擎实例
recommendation_engine = RecommendationEngine()