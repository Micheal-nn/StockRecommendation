"""
股票数据模型定义
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, Index, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class Stock(Base):
    """股票基本信息表"""
    __tablename__ = 'stocks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), unique=True, nullable=False, comment='股票代码')
    name = Column(String(50), nullable=False, comment='股票名称')
    asset_type = Column(String(10), default='stock', comment='资产类型: stock/etf/fund')
    market = Column(String(10), nullable=False, comment='市场：SH/SZ')
    industry = Column(String(50), comment='所属行业')
    sector = Column(String(50), comment='所属板块')
    listing_date = Column(DateTime, comment='上市日期')
    total_shares = Column(Float, comment='总股本')
    float_shares = Column(Float, comment='流通股本')
    is_active = Column(Boolean, default=True, comment='是否活跃')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联关系
    quotes = relationship("StockQuote", back_populates="stock")
    financials = relationship("FinancialData", back_populates="stock")
    recommendations = relationship("Recommendation", back_populates="stock")

    __table_args__ = (
        Index('idx_stock_code', 'code'),
        Index('idx_stock_market', 'market'),
        Index('idx_stock_industry', 'industry'),
        Index('idx_asset_type', 'asset_type'),
    )

class StockQuote(Base):
    """股票行情数据表"""
    __tablename__ = 'stock_quotes'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_code = Column(String(10), ForeignKey('stocks.code'), nullable=False, comment='股票代码')
    date = Column(DateTime, nullable=False, comment='日期')
    open_price = Column(Float, comment='开盘价')
    close_price = Column(Float, comment='收盘价')
    high_price = Column(Float, comment='最高价')
    low_price = Column(Float, comment='最低价')
    volume = Column(Float, comment='成交量')
    amount = Column(Float, comment='成交额')
    change_amount = Column(Float, comment='涨跌额')
    change_pct = Column(Float, comment='涨跌幅(%)')
    amplitude = Column(Float, comment='振幅(%)')
    turnover = Column(Float, comment='换手率(%)')
    volume_ratio = Column(Float, comment='量比')
    pe_ratio = Column(Float, comment='市盈率')
    pb_ratio = Column(Float, comment='市净率')
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关联关系
    stock = relationship("Stock", back_populates="quotes")
    
    __table_args__ = (
        Index('idx_quote_stock_code', 'stock_code'),
        Index('idx_quote_date', 'date'),
        Index('idx_quote_stock_date', 'stock_code', 'date'),
    )

class FinancialData(Base):
    """财务数据表"""
    __tablename__ = 'financial_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_code = Column(String(10), ForeignKey('stocks.code'), nullable=False, comment='股票代码')
    report_date = Column(DateTime, nullable=False, comment='报告期')
    report_type = Column(String(20), comment='报告类型：年报/半年报/季报')
    
    # 主要财务指标
    total_revenue = Column(Float, comment='营业总收入')
    net_profit = Column(Float, comment='净利润')
    total_assets = Column(Float, comment='总资产')
    total_equity = Column(Float, comment='股东权益')
    
    # 财务比率
    roe = Column(Float, comment='净资产收益率(%)')
    roa = Column(Float, comment='总资产收益率(%)')
    gross_margin = Column(Float, comment='毛利率(%)')
    net_margin = Column(Float, comment='净利率(%)')
    debt_ratio = Column(Float, comment='资产负债率(%)')
    current_ratio = Column(Float, comment='流动比率')
    quick_ratio = Column(Float, comment='速动比率')
    
    # 估值指标
    pe_ratio = Column(Float, comment='市盈率')
    pb_ratio = Column(Float, comment='市净率')
    ps_ratio = Column(Float, comment='市销率')
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联关系
    stock = relationship("Stock", back_populates="financials")
    
    __table_args__ = (
        Index('idx_financial_stock_code', 'stock_code'),
        Index('idx_financial_report_date', 'report_date'),
        Index('idx_financial_stock_date', 'stock_code', 'report_date'),
    )

class Strategy(Base):
    """选股策略表"""
    __tablename__ = 'strategies'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, comment='策略名称')
    description = Column(Text, comment='策略描述')
    strategy_type = Column(String(50), comment='策略类型：技术/基本面/资金/情绪')
    
    # 策略参数（JSON格式存储）
    parameters = Column(Text, comment='策略参数')
    
    # 策略条件
    conditions = Column(Text, comment='选股条件')
    
    is_active = Column(Boolean, default=True, comment='是否启用')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联关系
    recommendations = relationship("Recommendation", back_populates="strategy")
    
    __table_args__ = (
        Index('idx_strategy_type', 'strategy_type'),
        Index('idx_strategy_active', 'is_active'),
    )

class Recommendation(Base):
    """推荐记录表"""
    __tablename__ = 'recommendations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_code = Column(String(10), ForeignKey('stocks.code'), nullable=False, comment='股票代码')
    strategy_id = Column(Integer, ForeignKey('strategies.id'), nullable=False, comment='策略ID')
    recommend_date = Column(DateTime, nullable=False, comment='推荐日期')
    
    # 推荐信息
    recommend_price = Column(Float, comment='推荐时价格')
    target_price = Column(Float, comment='目标价格')
    stop_loss_price = Column(Float, comment='止损价格')
    position_size = Column(Float, comment='建议仓位比例')
    
    # 推荐评分和理由
    score = Column(Float, comment='推荐评分(0-100)')
    reason = Column(Text, comment='推荐理由')
    technical_signals = Column(Text, comment='技术面信号')
    fundamental_signals = Column(Text, comment='基本面信号')
    
    # 推荐状态
    status = Column(String(20), default='active', comment='状态：active/closed/cancelled')
    
    # 执行结果
    executed_price = Column(Float, comment='执行价格')
    close_price = Column(Float, comment='平仓价格')
    profit_loss = Column(Float, comment='盈亏金额')
    profit_loss_pct = Column(Float, comment='盈亏比例')
    close_date = Column(DateTime, comment='平仓日期')
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联关系
    stock = relationship("Stock", back_populates="recommendations")
    strategy = relationship("Strategy", back_populates="recommendations")
    
    __table_args__ = (
        Index('idx_recommendation_stock_code', 'stock_code'),
        Index('idx_recommendation_strategy_id', 'strategy_id'),
        Index('idx_recommendation_date', 'recommend_date'),
        Index('idx_recommendation_status', 'status'),
    )

class MarketOverview(Base):
    """市场概况表"""
    __tablename__ = 'market_overview'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, nullable=False, comment='日期')
    
    # 主要指数
    sh_index = Column(Float, comment='上证指数')
    sh_change = Column(Float, comment='上证指数涨跌幅')
    sz_index = Column(Float, comment='深证成指')
    sz_change = Column(Float, comment='深证成指涨跌幅')
    cy_index = Column(Float, comment='创业板指')
    cy_change = Column(Float, comment='创业板指涨跌幅')
    
    # 市场统计
    total_market_value = Column(Float, comment='总市值')
    total_volume = Column(Float, comment='总成交量')
    total_amount = Column(Float, comment='总成交额')
    
    # 涨跌统计
    rising_count = Column(Integer, comment='上涨家数')
    falling_count = Column(Integer, comment='下跌家数')
    flat_count = Column(Integer, comment='平盘家数')
    limit_up_count = Column(Integer, comment='涨停家数')
    limit_down_count = Column(Integer, comment='跌停家数')
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_market_date', 'date'),
    )

class PushLog(Base):
    """推送日志表"""
    __tablename__ = 'push_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    push_date = Column(DateTime, nullable=False, comment='推送日期')
    push_type = Column(String(20), comment='推送类型：email/wechat/sms')
    recipient = Column(String(100), comment='接收者')
    
    # 推送内容
    title = Column(String(200), comment='推送标题')
    content = Column(Text, comment='推送内容')
    recommendation_ids = Column(Text, comment='推荐ID列表')
    
    # 推送结果
    status = Column(String(20), comment='状态：success/failed/pending')
    error_message = Column(Text, comment='错误信息')
    sent_at = Column(DateTime, comment='发送时间')
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_push_date', 'push_date'),
        Index('idx_push_status', 'status'),
    )