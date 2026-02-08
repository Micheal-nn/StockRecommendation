"""
Create sample ETF/fund data for testing
"""
import sys
sys.path.insert(0, '.')

import io
# Fix Windows encoding issue
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from datetime import datetime
from src.data.database import init_database, get_db
from src.data.models import Stock, Strategy, Recommendation as Rec

def create_sample_etf_fund_data():
    """Create sample ETF/fund data"""
    init_database()

    # Sample ETFs and Funds
    etf_fund_data = [
        {
            "code": "510300",
            "name": "沪深300ETF",
            "market": "SH",
            "industry": "指数ETF",
            "sector": "宽基",
            "asset_type": "etf"
        },
        {
            "code": "510500",
            "name": "中证500ETF",
            "market": "SH",
            "industry": "指数ETF",
            "sector": "中小盘",
            "asset_type": "etf"
        },
        {
            "code": "159915",
            "name": "创业板ETF",
            "market": "SZ",
            "industry": "指数ETF",
            "sector": "成长型",
            "asset_type": "etf"
        },
        {
            "code": "110020",
            "name": "易方达沪深300非银ETF",
            "market": "SH",
            "industry": "行业ETF",
            "sector": "非银金融",
            "asset_type": "etf"
        },
        {
            "code": "512100",
            "name": "中证1000ETF",
            "market": "SH",
            "industry": "指数ETF",
            "sector": "中证1000",
            "asset_type": "etf"
        },
        {
            "code": "110022",
            "name": "易方达消费行业",
            "market": "SH",
            "industry": "消费",
            "sector": "主要消费",
            "asset_type": "fund"
        },
        {
            "code": "110022",
            "name": "易方达消费行业",
            "market": "SH",
            "industry": "消费",
            "sector": "主要消费",
            "asset_type": "fund"
        },
        {
            "code": "110022",
            "name": "易方达消费行业",
            "market": "SH",
            "industry": "消费",
            "sector": "主要消费",
            "asset_type": "fund"
        },
        {
            "code": "110022",
            "name": "易方达消费行业",
            "market": "SH",
            "industry": "消费",
            "sector": "主要消费",
            "asset_type": "fund"
        }
    ]

    db = get_db()
    try:
        # Insert ETFs and Funds
        for asset in etf_fund_data:
            existing = db.query(Stock).filter(Stock.code == asset["code"]).first()
            if not existing:
                stock = Stock(**asset)
                db.add(stock)
                print(f"✅ 添加: {asset['name']} ({asset['code']}) - {asset['asset_type']}")

        db.commit()

        # Add ETF/Fund recommendations
        strategy = db.query(Strategy).filter(Strategy.name == "测试策略").first()
        if not strategy:
            strategy = Strategy(
                name="指数ETF策略",
                description="用于测试ETF推荐的策略",
                strategy_type="技术",
                is_active=True
            )
            db.add(strategy)
            db.flush()
            strategy_id = strategy.id
        else:
            strategy_id = strategy.id

        today = datetime.now()
        # Create ETF recommendations (all ETFs in list)
        for i, asset in enumerate(etf_fund_data[:6]):  # Recommend all 6 ETFs
            recommendation = Rec(
                stock_code=asset["code"],
                strategy_id=strategy_id,
                recommend_date=today,
                recommend_price=2.5 + (i * 0.3),
                target_price=2.8 + (i * 0.35),
                stop_loss_price=2.4 + (i * 0.28),
                position_size=0.1,
                score=75 + (i * 3),
                reason=f"ETF推荐理由: {asset['sector']}板块表现强势，指数走势向上，建议配置{asset['name']}",
                technical_signals='["指数突破", "资金流入", "技术面强势"]',
                fundamental_signals='',
                status='active'
            )

            # Check if exists
            existing = db.query(Rec).filter(
                Rec.stock_code == asset["code"],
                Rec.strategy_id == strategy_id,
                Rec.recommend_date >= today.date()
            ).first()

            if not existing:
                db.add(recommendation)
                print(f"✅ 添加ETF推荐: {asset['name']}")

        db.commit()
        print(f"✅ 成功创建ETF/基金数据")

    except Exception as e:
        db.rollback()
        print(f"❌ 创建ETF/基金数据失败: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_sample_etf_fund_data()
