"""
Generate sample historical recommendations for testing
"""
import sys
import io
# Fix Windows encoding issue
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, '.')

from datetime import datetime, timedelta
from src.data.database import init_database, get_db
from src.data.models import Stock, Strategy, Recommendation

def create_sample_historical_data():
    """Create sample historical recommendations"""
    init_database()

    # Sample stocks
    stocks_data = [
        {"code": "000001", "name": "平安银行", "market": "SZ", "industry": "银行"},
        {"code": "000002", "name": "万科A", "market": "SZ", "industry": "房地产"},
        {"code": "600036", "name": "招商银行", "market": "SH", "industry": "银行"},
        {"code": "600519", "name": "贵州茅台", "market": "SH", "industry": "食品饮料"},
        {"code": "000333", "name": "美的集团", "market": "SZ", "industry": "家电"},
    ]

    # Sample strategy
    strategy_data = {
        "name": "测试策略",
        "description": "用于测试历史推荐的策略",
        "strategy_type": "技术",
        "is_active": True
    }

    db = get_db()
    try:
        # Insert stocks
        for stock_data in stocks_data:
            existing = db.query(Stock).filter(Stock.code == stock_data["code"]).first()
            if not existing:
                stock = Stock(**stock_data)
                db.add(stock)

        # Insert strategy
        existing_strategy = db.query(Strategy).filter(Strategy.name == strategy_data["name"]).first()
        if not existing_strategy:
            strategy = Strategy(**strategy_data)
            db.add(strategy)
            db.flush()
            strategy_id = strategy.id
        else:
            strategy_id = existing_strategy.id

        db.commit()

        # Generate historical recommendations for the last 5 trading days
        today = datetime.now()
        trading_days = []

        # Go back and find trading days (skip weekends)
        for i in range(10):
            date = today - timedelta(days=i)
            if date.weekday() < 5:  # 0-4 are Monday to Friday
                trading_days.append(date)
                if len(trading_days) >= 5:
                    break

        trading_days.reverse()  # Oldest first

        # Create recommendations for each trading day
        for i, recommend_date in enumerate(trading_days):
            # Pick 2-3 stocks per day
            num_stocks = 2 if i < 3 else 3

            for j in range(num_stocks):
                stock_code = stocks_data[(i + j) % len(stocks_data)]["code"]

                # Create recommendation with varied scores and outcomes
                recommend_price = 10.0 + (i * j * 0.5)

                # Vary status based on date
                if i <= 2:  # Older recommendations - some closed
                    status = "closed" if j % 2 == 0 else "active"
                else:  # Recent recommendations - all active
                    status = "active"

                recommendation = Recommendation(
                    stock_code=stock_code,
                    strategy_id=strategy_id,
                    recommend_date=recommend_date,
                    recommend_price=recommend_price,
                    target_price=recommend_price * 1.15 if j % 2 == 0 else recommend_price * 1.2,
                    stop_loss_price=recommend_price * 0.92,
                    position_size=0.05 + (j * 0.01),
                    score=70 + (j * 5) + (i % 2 * 3),
                    reason=f"测试推荐理由 - 技术面: MACD金叉, 基本面: 估值合理",
                    technical_signals='["MACD金叉", "RSI超卖", "放量突破"]',
                    fundamental_signals='',
                    status=status
                )

                # Add close details for closed recommendations
                if status == "closed":
                    # Simulate some wins and some losses
                    if j % 3 == 0:  # Win
                        close_price = recommend_price * 1.12
                    elif j % 3 == 1:  # Loss
                        close_price = recommend_price * 0.92
                    else:  # Small win
                        close_price = recommend_price * 1.05

                    close_date = recommend_date + timedelta(days=3)
                    recommendation.close_price = close_price
                    recommendation.close_date = close_date
                    recommendation.profit_loss = close_price - recommend_price
                    recommendation.profit_loss_pct = (close_price / recommend_price - 1) * 100

                # Check if this recommendation already exists
                existing = db.query(Recommendation).filter(
                    Recommendation.stock_code == stock_code,
                    Recommendation.strategy_id == strategy_id,
                    Recommendation.recommend_date == recommend_date
                ).first()

                if not existing:
                    db.add(recommendation)

        db.commit()
        print(f"✅ 成功生成 {len(trading_days)} 天的样本历史推荐数据")
        print(f"📊 推荐日期: {[d.strftime('%Y-%m-%d') for d in trading_days]}")

    except Exception as e:
        db.rollback()
        print(f"❌ 生成历史数据失败: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_sample_historical_data()
