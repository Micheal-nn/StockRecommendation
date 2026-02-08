"""
Historical Recommendations API Endpoints
Add endpoints to access historical recommendations for weekend viewing and verification
"""
import random
import json
from datetime import datetime, timedelta, date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.data.database import get_db
from src.data.models import Recommendation, Stock

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])

class HistoricalRecommendationResponse(BaseModel):
    """Historical recommendation response"""
    id: int
    stock_code: str
    stock_name: str
    recommend_date: str
    recommend_price: float
    current_price: Optional[float] = None
    close_price: Optional[float] = None
    target_price: Optional[float]
    stop_loss_price: Optional[float]
    position_size: float
    score: float
    reason: str
    reasons: List[str]  # Parsed list of reasons
    signals: List[str]  # Technical signals
    status: str
    profit_loss: Optional[float] = None
    profit_loss_pct: Optional[float] = None
    recommendation: str
    risk_level: str
    days_held: Optional[int] = None
    close_date: Optional[str] = None
    asset_type: Optional[str] = None  # stock/etf/fund

class PerformanceSummary(BaseModel):
    """Performance summary"""
    total_recommendations: int
    active_recommendations: int
    closed_recommendations: int
    win_rate: float
    average_profit_pct: float
    average_loss_pct: float
    max_profit_pct: float
    max_loss_pct: float
    best_stock: Optional[str]
    worst_stock: Optional[str]

def get_recommendation_label(score: float) -> str:
    """Get recommendation label from score"""
    if score >= 85:
        return "强烈推荐"
    elif score >= 75:
        return "推荐"
    elif score >= 65:
        return "中性"
    else:
        return "观察"

def get_risk_level_from_score(score: float) -> str:
    """Get risk level from score"""
    if score >= 80:
        return "低风险"
    elif score >= 70:
        return "中等风险"
    else:
        return "高风险"

def calculate_days_held(recommend_date, close_date) -> Optional[int]:
    """Calculate days held"""
    try:
        start = recommend_date.date() if hasattr(recommend_date, 'date') else recommend_date
        end = close_date.date() if hasattr(close_date, 'date') else close_date
        
        return (end - start).days if end and start else None
    except:
        return None

@router.get("/historical", response_model=List[HistoricalRecommendationResponse])
async def get_historical_recommendations(
    days: int = Query(7, description="Number of days to look back", ge=1, le=30),
    status_filter: Optional[str] = Query(None, description="Filter by status: active/closed/all"),
    min_score: Optional[int] = Query(None, description="Minimum score", ge=0, le=100),
    asset_type: Optional[str] = Query(None, description="Filter by asset type: stock/etf/fund"),
    db: Session = Depends(get_db)
):
    """Get historical recommendations for the last N days"""

    try:
        # Calculate date range
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)

        # Query recommendations and deduplicate by stock_code and recommend_date
        # Keep only the highest-scored recommendation for each stock on each date
        from sqlalchemy import func
        from sqlalchemy.sql import label

        subquery = db.query(
            Recommendation.stock_code,
            Recommendation.recommend_date,
            func.max(Recommendation.score).label('max_score')
        ).filter(
            Recommendation.recommend_date >= start_date,
            Recommendation.recommend_date <= end_date
        ).group_by(
            Recommendation.stock_code,
            Recommendation.recommend_date
        ).subquery()

        query = db.query(Recommendation).join(
            subquery,
            (Recommendation.stock_code == subquery.c.stock_code) &
            (Recommendation.recommend_date == subquery.c.recommend_date) &
            (Recommendation.score == subquery.c.max_score)
        )

        # Apply status filter
        if status_filter and status_filter.lower() in ['active', 'closed']:
            query = query.filter(Recommendation.status == status_filter.lower())

        # Apply score filter
        if min_score is not None:
            query = query.filter(Recommendation.score >= min_score)

        # Apply asset_type filter
        if asset_type and asset_type.lower() in ['stock', 'etf', 'fund']:
            query = query.join(Stock).filter(Stock.asset_type == asset_type.lower())

        # Get results
        recommendations = query.order_by(Recommendation.recommend_date.desc(), Recommendation.score.desc()).all()
        
        # Build response
        result = []
        for rec in recommendations:
            # Get stock info
            stock = db.query(Stock).filter(Stock.code == rec.stock_code).first()
            stock_name = stock.name if stock else ""
            asset_type = stock.asset_type if stock else None
            
            # Calculate days held
            days_held = calculate_days_held(rec.recommend_date, rec.close_date)
            
            # Determine current price (use close price if closed, else recommend price)
            current_price = rec.close_price if rec.close_price else rec.recommend_price
            
            # Parse reasons from JSON or use reason string
            reasons_list = []
            if rec.reason:
                try:
                    parsed = json.loads(rec.reason)
                    if isinstance(parsed, list):
                        reasons_list = parsed
                    else:
                        reasons_list = [rec.reason]
                except json.JSONDecodeError:
                    reasons_list = [rec.reason] if rec.reason else []
            
            # Parse technical signals from JSON
            signals_list = []
            if rec.technical_signals:
                try:
                    signals_list = json.loads(rec.technical_signals)
                    if not isinstance(signals_list, list):
                        signals_list = [str(signals_list)]
                except json.JSONDecodeError:
                    signals_list = [rec.technical_signals] if rec.technical_signals else []
            
            result.append(HistoricalRecommendationResponse(
                id=rec.id,
                stock_code=rec.stock_code,
                stock_name=stock_name,
                recommend_date=rec.recommend_date.strftime('%Y-%m-%d'),
                recommend_price=rec.recommend_price,
                current_price=current_price,
                close_price=rec.close_price,
                target_price=rec.target_price,
                stop_loss_price=rec.stop_loss_price,
                position_size=rec.position_size,
                score=rec.score,
                reason=rec.reason if rec.reason else "",
                reasons=reasons_list,
                signals=signals_list,
                status=rec.status,
                profit_loss=rec.profit_loss,
                profit_loss_pct=rec.profit_loss_pct,
                recommendation=get_recommendation_label(rec.score),
                risk_level=get_risk_level_from_score(rec.score),
                days_held=days_held,
                close_date=rec.close_date.strftime('%Y-%m-%d') if rec.close_date else None,
                asset_type=asset_type
            ))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching historical recommendations: {str(e)}")

@router.get("/yesterday", response_model=List[HistoricalRecommendationResponse])
async def get_yesterday_recommendations(db: Session = Depends(get_db)):
    """Get yesterday's recommendations (Friday if today is Saturday/Sunday)"""
    
    try:
        today = datetime.now().date()
        
        # If today is weekend, get Friday's recommendations
        if today.weekday() == 5:  # Saturday
            target_date = today - timedelta(days=1)  # Friday
        elif today.weekday() == 6:  # Sunday
            target_date = today - timedelta(days=2)  # Friday
        else:
            target_date = today - timedelta(days=1)  # Yesterday
        
        # Get recommendations
        recommendations = db.query(Recommendation).filter(
            Recommendation.recommend_date >= target_date,
            Recommendation.recommend_date < target_date + timedelta(days=1)
        ).order_by(Recommendation.score.desc()).all()
        
        # Build response
        result = []
        for rec in recommendations:
            stock = db.query(Stock).filter(Stock.code == rec.stock_code).first()
            stock_name = stock.name if stock else ""
            asset_type = stock.asset_type if stock else None
            
            days_held = calculate_days_held(rec.recommend_date, rec.close_date)
            current_price = rec.close_price if rec.close_price else rec.recommend_price
            
            # Parse reasons from JSON
            reasons_list = []
            if rec.reason:
                try:
                    parsed = json.loads(rec.reason)
                    if isinstance(parsed, list):
                        reasons_list = parsed
                    else:
                        reasons_list = [rec.reason]
                except json.JSONDecodeError:
                    reasons_list = [rec.reason] if rec.reason else []
            
            # Parse technical signals
            signals_list = []
            if rec.technical_signals:
                try:
                    signals_list = json.loads(rec.technical_signals)
                    if not isinstance(signals_list, list):
                        signals_list = [str(signals_list)]
                except json.JSONDecodeError:
                    signals_list = [rec.technical_signals] if rec.technical_signals else []
            
            result.append(HistoricalRecommendationResponse(
                id=rec.id,
                stock_code=rec.stock_code,
                stock_name=stock_name,
                recommend_date=rec.recommend_date.strftime('%Y-%m-%d'),
                recommend_price=rec.recommend_price,
                current_price=current_price,
                close_price=rec.close_price,
                target_price=rec.target_price,
                stop_loss_price=rec.stop_loss_price,
                position_size=rec.position_size,
                score=rec.score,
                reason=rec.reason if rec.reason else "",
                reasons=reasons_list,
                signals=signals_list,
                status=rec.status,
                profit_loss=rec.profit_loss,
                profit_loss_pct=rec.profit_loss_pct,
                recommendation=get_recommendation_label(rec.score),
                risk_level=get_risk_level_from_score(rec.score),
                days_held=days_held,
                close_date=rec.close_date.strftime('%Y-%m-%d') if rec.close_date else None,
                asset_type=asset_type
            ))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching yesterday's recommendations: {str(e)}")

@router.get("/performance", response_model=PerformanceSummary)
async def get_performance_summary(
    days: int = Query(30, description="Number of days to analyze", ge=1, le=365),
    asset_type: Optional[str] = Query(None, description="Filter by asset type: stock/etf/fund"),
    db: Session = Depends(get_db)
):
    """Get recommendation performance summary"""
    
    try:
        # Calculate date range
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        # Query recommendations
        query = db.query(Recommendation).filter(
            Recommendation.recommend_date >= start_date,
            Recommendation.recommend_date <= end_date
        )
        
        # Apply asset_type filter
        if asset_type and asset_type.lower() in ['stock', 'etf', 'fund']:
            query = query.join(Stock).filter(Stock.asset_type == asset_type.lower())
        
        recommendations = query.all()
        
        if not recommendations:
            return PerformanceSummary(
                total_recommendations=0,
                active_recommendations=0,
                closed_recommendations=0,
                win_rate=0.0,
                average_profit_pct=0.0,
                average_loss_pct=0.0,
                max_profit_pct=0.0,
                max_loss_pct=0.0,
                best_stock=None,
                worst_stock=None
            )
        
        # Calculate statistics
        total = len(recommendations)
        active = sum(1 for r in recommendations if r.status == 'active')
        closed = sum(1 for r in recommendations if r.status == 'closed')
        
        # Win rate
        winning = [r for r in recommendations if r.status == 'closed' and r.profit_loss_pct and r.profit_loss_pct > 0]
        losing = [r for r in recommendations if r.status == 'closed' and r.profit_loss_pct and r.profit_loss_pct < 0]
        
        win_rate = (len(winning) / closed * 100) if closed > 0 else 0.0
        
        # Average profit/loss
        avg_profit_pct = sum(r.profit_loss_pct for r in winning) / len(winning) if winning else 0.0
        avg_loss_pct = sum(r.profit_loss_pct for r in losing) / len(losing) if losing else 0.0
        
        # Max profit/loss
        max_profit_pct = max((r.profit_loss_pct or 0) for r in winning) if winning else 0.0
        max_loss_pct = min((r.profit_loss_pct or 0) for r in losing) if losing else 0.0
        
        # Best/worst stocks
        best_stock = winning[0].stock_code if winning else None
        worst_stock = losing[0].stock_code if losing else None
        
        # Get best/worst stock names
        if best_stock:
            best_stock_name = db.query(Stock).filter(Stock.code == best_stock).first()
            best_stock = f"{best_stock_name.name}({best_stock})" if best_stock_name else best_stock
        
        if worst_stock:
            worst_stock_name = db.query(Stock).filter(Stock.code == worst_stock).first()
            worst_stock = f"{worst_stock_name.name}({worst_stock})" if worst_stock_name else worst_stock
        
        return PerformanceSummary(
            total_recommendations=total,
            active_recommendations=active,
            closed_recommendations=closed,
            win_rate=round(win_rate, 2),
            average_profit_pct=round(avg_profit_pct, 2),
            average_loss_pct=round(avg_loss_pct, 2),
            max_profit_pct=round(max_profit_pct, 2),
            max_loss_pct=round(max_loss_pct, 2),
            best_stock=best_stock,
            worst_stock=worst_stock
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calculating performance: {str(e)}")

@router.get("/stock/{stock_code}/history")
async def get_stock_recommendation_history(
    stock_code: str,
    limit: int = Query(10, description="Number of recommendations to return", ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get recommendation history for a specific stock"""
    
    try:
        # Get recommendations for this stock
        recommendations = db.query(Recommendation).filter(
            Recommendation.stock_code == stock_code
        ).order_by(Recommendation.recommend_date.desc()).limit(limit).all()
        
        # Build response
        result = []
        for rec in recommendations:
            result.append({
                'id': rec.id,
                'recommend_date': rec.recommend_date.strftime('%Y-%m-%d'),
                'recommend_price': rec.recommend_price,
                'target_price': rec.target_price,
                'stop_loss_price': rec.stop_loss_price,
                'score': rec.score,
                'status': rec.status,
                'reason': rec.reason,
                'profit_loss': rec.profit_loss,
                'profit_loss_pct': rec.profit_loss_pct
            })
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching stock history: {str(e)}")

@router.post("/verify")
async def verify_recommendations(
    stock_codes: List[str],
    db: Session = Depends(get_db)
):
    """Verify and update recommendation results based on current prices"""
    
    try:
        updated_count = 0
        
        for stock_code in stock_codes:
            # Get recommendation
            rec = db.query(Recommendation).filter(
                Recommendation.stock_code == stock_code,
                Recommendation.status == 'active'
            ).first()
            
            if rec:
                # Simulate getting current price (in production, fetch from data source)
                # For now, use a random variation for demonstration
                current_price = round(rec.recommend_price * random.uniform(0.95, 1.15), 2)
                
                # Calculate profit/loss
                profit_loss = current_price - rec.recommend_price
                profit_loss_pct = (profit_loss / rec.recommend_price) * 100 if rec.recommend_price > 0 else 0
                
                # Check if should close
                should_close = (
                    profit_loss_pct >= 15 or  # Take profit
                    profit_loss_pct <= -10  # Stop loss
                )
                
                if should_close:
                    rec.status = 'closed'
                    rec.close_price = current_price
                    rec.close_date = datetime.now()
                    rec.profit_loss = profit_loss
                    rec.profit_loss_pct = profit_loss_pct
                    updated_count += 1
                
                db.flush()
        
        db.commit()
        
        return {
            "message": f"Verified {len(stock_codes)} recommendations",
            "updated": updated_count,
            "remaining": len(stock_codes) - updated_count
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error verifying recommendations: {str(e)}")