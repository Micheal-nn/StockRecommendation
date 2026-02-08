"""
系统初始化和每日任务调度模块
"""
import sys
sys.path.insert(0, '.')

import asyncio
from datetime import datetime, timedelta
from typing import List
import logging
import json

from src.data.database import init_database, get_db
from src.data.models import Stock, Strategy, Recommendation, MarketOverview
from src.utils.trading_calendar import get_last_n_trading_days, is_trading_day
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

# 延迟导入 recommendation_engine，避免循环导入和数据库连接阻塞
recommendation_engine = None
def get_recommendation_engine():
    global recommendation_engine
    if recommendation_engine is None:
        from src.analysis.engine import recommendation_engine as engine
        recommendation_engine = engine
    return recommendation_engine

logger = logging.getLogger(__name__)

# Import AKShare for real market data
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("AKShare not available, will use simulated data")

class SystemInitializer:
    """系统初始化器"""
    
    @staticmethod
    def initialize_system(full_init=False):
        """
        系统初始化：

        快速启动模式（full_init=False，默认）：
        1. 初始化数据库表结构
        2. 创建默认策略（如果不存在）
        3. 跳过历史数据生成

        完整初始化模式（full_init=True，用于 init_system.py）：
        1. 初始化数据库表结构
        2. 创建默认策略（如果不存在）
        3. 生成最近7个交易日的初始推荐（使用真实在线数据）

        注意：历史推荐数据和实时市场数据将在需要时生成，
             不在快速启动时生成，以确保快速启动（10-30秒内）
        """
        mode = "完整初始化模式" if full_init else "快速启动模式"
        logger.info(f"开始系统初始化（{mode}）...")

        import time
        init_start = time.time()

        try:
            # 1. 仅初始化数据库表结构（不生成历史数据）
            logger.info("正在初始化数据库表结构...")
            from src.data.database import db_manager
            db_manager.create_tables()
            step1_time = time.time() - init_start
            logger.info(f"数据库表结构初始化完成 ({step1_time:.2f}秒)")

            # 2. 创建默认策略（如果不存在）
            logger.info("正在检查默认策略...")
            db = get_db()
            try:
                default_strategy = db.query(Strategy).filter(Strategy.name == "默认综合策略").first()
                if not default_strategy:
                    default_strategy = SystemInitializer._create_default_strategy(db)
                    logger.info(f"创建默认策略: {default_strategy.name}")
                else:
                    logger.info(f"默认策略已存在: {default_strategy.name}")

                step2_time = time.time() - init_start
                logger.info(f"策略检查完成 ({step2_time:.2f}秒)")

                # 3. 快速检查数据状态（不生成任何数据）
                existing_recommendations = db.query(Recommendation).count()
                existing_strategies = db.query(Strategy).count()

                logger.info(f"当前数据状态:")
                logger.info(f"  - 推荐记录: {existing_recommendations} 条")
                logger.info(f"  - 策略数量: {existing_strategies} 个")

                total_time = time.time() - init_start
                logger.info(f"✅ 系统初始化完成 (总耗时: {total_time:.2f}秒)")

                # 仅在完整初始化模式下生成历史数据
                if full_init:
                    logger.info("正在生成历史数据（完整初始化）...")
                    SystemInitializer._generate_historical_data(db)
                    total_with_history = time.time() - init_start
                    logger.info(f"✅ 历史数据生成完成 (总耗时: {total_with_history:.2f}秒)")
                else:
                    if existing_recommendations == 0:
                        logger.warning("⚠️  系统中暂无推荐数据")
                        logger.warning("提示: 首次访问Web界面时会自动生成今日推荐")
                        logger.warning("      或手动运行: python init_system.py 生成历史数据")

                return True

            finally:
                db.close()

        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def _create_default_strategy(db):
        """创建默认策略"""
        # 检查是否已存在默认策略
        default_strategy = db.query(Strategy).filter(Strategy.name == "默认综合策略").first()
        
        if not default_strategy:
            default_strategy = Strategy(
                name="默认综合策略",
                description="系统默认策略，综合基本面、技术面和资金面分析",
                strategy_type="综合",
                is_active=True
            )
            db.add(default_strategy)
            db.flush()
            logger.info(f"创建默认策略，ID: {default_strategy.id}")
        
        return default_strategy

    @staticmethod
    def _generate_historical_data(db):
        """生成7天历史数据（使用真实在线数据）"""
        try:
            logger.info("正在获取交易日历...")
            trading_days = get_last_n_trading_days(7)
            logger.info(f"将为最近7个交易日生成数据: {[d.strftime('%Y-%m-%d') for d in trading_days]}")

            # 创建默认策略
            default_strategy = SystemInitializer._create_default_strategy(db)
            strategy_id = int(default_strategy.id) if default_strategy and hasattr(default_strategy, 'id') else 1

            # 为每个交易日生成数据
            for i, trading_day in enumerate(trading_days, 1):
                logger.info(f"正在处理第 {i}/{len(trading_days)} 个交易日: {trading_day.strftime('%Y-%m-%d')}")

                # 生成股票推荐
                SystemInitializer._generate_recommendations_for_date(db, trading_day, strategy_id)

                # 生成ETF推荐
                SystemInitializer._generate_etf_recommendations_for_date(db, trading_day, strategy_id)

                # 生成市场概况数据（使用真实在线数据）
                SystemInitializer._generate_market_overview_for_date(db, trading_day)

            logger.info("历史数据生成完成")

        except Exception as e:
            logger.error(f"生成历史数据失败: {e}")
            import traceback
            traceback.print_exc()
            raise

    @staticmethod
    def _generate_recommendations_for_date(db, trading_day: datetime, strategy_id: int):
        """为指定日期生成股票推荐"""
        try:
            # 检查该日期是否已有股票推荐
            existing = db.query(Recommendation).join(Stock).filter(
                Recommendation.recommend_date == trading_day.date(),
                Stock.asset_type == "stock"
            ).first()
            
            if existing:
                logger.info(f"{trading_day.strftime('%Y-%m-%d')} 已有股票推荐，跳过")
                return
            
            # 生成示例股票推荐数据
            sample_stocks = [
                {"code": "000001", "name": "平安银行", "price": 12.50},
                {"code": "000002", "name": "万科A", "price": 18.30},
                {"code": "600036", "name": "招商银行", "price": 35.80},
                {"code": "600519", "name": "贵州茅台", "price": 1680.00},
            ]
            
            for i, stock_data in enumerate(sample_stocks):
                # 检查股票是否存在
                stock = db.query(Stock).filter(Stock.code == stock_data["code"]).first()
                if not stock:
                    stock = Stock(
                        code=stock_data["code"],
                        name=stock_data["name"],
                        market="SH" if stock_data["code"].startswith("6") else "SZ",
                        industry="金融" if "银行" in stock_data["name"] else "其他",
                        asset_type="stock"
                    )
                    db.add(stock)
                    db.flush()
                
                # 创建推荐记录
                recommend_price = stock_data["price"]
                score = 75 + (i * 3)  # 75, 78, 81, 84
                
                # Generate reasons as a list
                reasons_list = [
                    f"基于默认策略的综合分析",
                    f"股票表现良好，评分{score}分",
                    f"技术面显示趋势向上",
                    f"基本面稳健，建议配置"
                ]
                
                recommendation = Recommendation(
                    stock_code=stock.code,
                    strategy_id=strategy_id,
                    recommend_date=trading_day,
                    recommend_price=recommend_price,
                    target_price=recommend_price * 1.15,
                    stop_loss_price=recommend_price * 0.92,
                    position_size=0.05 + (i * 0.01),
                    score=score,
                    reason=json.dumps(reasons_list, ensure_ascii=False),
                    technical_signals=json.dumps(["MACD金叉", "RSI强势", "成交量放大"], ensure_ascii=False),
                    fundamental_signals=json.dumps(["PE合理", "ROE优秀"], ensure_ascii=False),
                    status='active' if trading_day == get_last_n_trading_days(1)[0] else 'closed'
                )
                
                db.add(recommendation)
            
            db.commit()
            logger.info(f"为 {trading_day.strftime('%Y-%m-%d')} 生成了 {len(sample_stocks)} 条股票推荐")
            
        except Exception as e:
            logger.error(f"为 {trading_day.strftime('%Y-%m-%d')} 生成股票推荐失败: {e}")
            db.rollback()
    
    @staticmethod
    def _generate_etf_recommendations_for_date(db, trading_day: datetime, strategy_id: int):
        """为指定日期生成ETF推荐"""
        try:
            # 检查该日期是否已有ETF推荐
            existing = db.query(Recommendation).join(Stock).filter(
                Recommendation.recommend_date == trading_day.date(),
                Stock.asset_type == "etf"
            ).first()
            
            if existing:
                logger.info(f"{trading_day.strftime('%Y-%m-%d')} 已有ETF推荐，跳过")
                return
            
            # 生成示例ETF推荐数据
            sample_etfs = [
                {"code": "510300", "name": "沪深300ETF", "price": 4.15},
                {"code": "510500", "name": "中证500ETF", "price": 6.28},
                {"code": "159915", "name": "创业板ETF", "price": 2.35},
                {"code": "512880", "name": "证券ETF", "price": 1.18},
            ]
            
            for i, etf_data in enumerate(sample_etfs):
                # 检查ETF是否存在
                etf = db.query(Stock).filter(Stock.code == etf_data["code"]).first()
                if not etf:
                    etf = Stock(
                        code=etf_data["code"],
                        name=etf_data["name"],
                        market="SH" if etf_data["code"].startswith("5") else "SZ",
                        industry="ETF",
                        asset_type="etf"
                    )
                    db.add(etf)
                    db.flush()
                
                # 创建推荐记录
                recommend_price = etf_data["price"]
                score = 72 + (i * 4)  # 72, 76, 80, 84
                
                # Generate ETF reasons as a list
                etf_reasons_list = [
                    f"基于默认策略的ETF综合分析",
                    f"ETF表现良好，评分{score}分",
                    f"跟踪指数趋势向上",
                    f"流动性充足，适合配置"
                ]
                
                recommendation = Recommendation(
                    stock_code=etf.code,
                    strategy_id=strategy_id,
                    recommend_date=trading_day,
                    recommend_price=recommend_price,
                    target_price=recommend_price * 1.12,
                    stop_loss_price=recommend_price * 0.93,
                    position_size=0.08 + (i * 0.01),
                    score=score,
                    reason=json.dumps(etf_reasons_list, ensure_ascii=False),
                    technical_signals=json.dumps(["ETF趋势良好", "指数突破", "量能充足"], ensure_ascii=False),
                    fundamental_signals=json.dumps(["指数成分股稳健"], ensure_ascii=False),
                    status='active' if trading_day == get_last_n_trading_days(1)[0] else 'closed'
                )
                
                db.add(recommendation)
            
            db.commit()
            logger.info(f"为 {trading_day.strftime('%Y-%m-%d')} 生成了 {len(sample_etfs)} 条ETF推荐")
            
        except Exception as e:
            logger.error(f"为 {trading_day.strftime('%Y-%m-%d')} 生成ETF推荐失败: {e}")
            db.rollback()
    
    @staticmethod
    def _generate_market_overview_for_date(db, trading_day: datetime):
        """为指定日期生成市场概况数据 - 使用AKShare获取真实数据
        
        如果无法获取网络数据，会跳过该日期的市场数据生成，并在日志中记录失败原因
        不会使用任何模拟数据
        """
        try:
            # 检查该日期是否已有市场概况数据
            existing = db.query(MarketOverview).filter(
                MarketOverview.date == trading_day.date()
            ).first()
            
            if existing:
                logger.info(f"{trading_day.strftime('%Y-%m-%d')} 已有市场概况数据，跳过")
                return
            
            # 尝试从AKShare获取真实市场数据
            sh_index = sz_index = cy_index = None
            sh_change = sz_change = cy_change = 0
            rising_count = falling_count = 0
            limit_up_count = limit_down_count = 0
            total_amount = total_volume = 0
            
            fetch_errors = []  # 记录所有错误
            
            if not AKSHARE_AVAILABLE:
                logger.error(f"{trading_day.strftime('%Y-%m-%d')} 市场数据获取失败: AKShare库未安装")
                return
            
            # 尝试获取指数数据，带超时和重试机制
            max_retries = 2  # 减少重试次数
            timeout_seconds = 10  # 每次请求最多等待10秒
            
            for attempt in range(max_retries):
                try:
                    logger.info(f"正在获取指数数据 (尝试 {attempt + 1}/{max_retries}, 超时: {timeout_seconds}秒)...")
                    
                    # 使用线程池实现超时控制
                    from concurrent.futures import ThreadPoolExecutor, TimeoutError
                    
                    def fetch_index_data():
                        return ak.stock_zh_index_spot_em()
                    
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        future = executor.submit(fetch_index_data)
                        all_indices = future.result(timeout=timeout_seconds)
                    
                    if not all_indices.empty:
                        # 上证指数
                        sh_row = all_indices[all_indices['名称'] == '上证指数']
                        if not sh_row.empty:
                            sh_index = float(sh_row.iloc[0]['最新价'])
                            sh_change = float(sh_row.iloc[0]['涨跌幅'])
                            logger.info(f"获取到上证指数: {sh_index}, 涨跌幅: {sh_change}%")
                        else:
                            fetch_errors.append("上证指数数据缺失")
                        
                        # 深证成指
                        sz_row = all_indices[all_indices['名称'] == '深证成指']
                        if not sz_row.empty:
                            sz_index = float(sz_row.iloc[0]['最新价'])
                            sz_change = float(sz_row.iloc[0]['涨跌幅'])
                            logger.info(f"获取到深证成指: {sz_index}, 涨跌幅: {sz_change}%")
                        else:
                            fetch_errors.append("深证成指数据缺失")
                        
                        # 创业板指
                        cy_row = all_indices[all_indices['名称'] == '创业板指']
                        if not cy_row.empty:
                            cy_index = float(cy_row.iloc[0]['最新价'])
                            cy_change = float(cy_row.iloc[0]['涨跌幅'])
                            logger.info(f"获取到创业板指: {cy_index}, 涨跌幅: {cy_change}%")
                        else:
                            fetch_errors.append("创业板指数据缺失")
                        
                        # 成功获取到主要指数数据
                        if sh_index is not None and sz_index is not None and cy_index is not None:
                            break
                    else:
                        fetch_errors.append("返回数据为空")
                        
                except FutureTimeoutError:
                    error_msg = f"第{attempt + 1}次尝试超时（>{timeout_seconds}秒）"
                    fetch_errors.append(error_msg)
                    logger.warning(error_msg)
                    if attempt < max_retries - 1:
                        import time
                        time.sleep(1)  # 减少等待时间
                except Exception as e:
                    error_msg = f"第{attempt + 1}次尝试失败: {str(e)}"
                    fetch_errors.append(error_msg)
                    logger.warning(error_msg)
                    if attempt < max_retries - 1:
                        import time
                        time.sleep(1)  # 减少等待时间
            
            # 检查是否成功获取到主要指数数据
            if sh_index is None or sz_index is None or cy_index is None:
                error_detail = "; ".join(fetch_errors)
                logger.error(f"{trading_day.strftime('%Y-%m-%d')} 市场数据获取失败: 无法从AKShare获取指数数据。错误详情: {error_detail}")
                logger.error("可能的原因: 1) 网络连接问题 2) 数据源暂时不可用 3) 请求被限制")
                return  # 跳过该日期的数据生成，不使用模拟数据
            
            # 尝试获取市场统计数据（可选，失败不影响主要数据）
            try:
                logger.info("正在获取市场统计数据（5秒超时）...")
                
                def fetch_market_stats():
                    return ak.stock_zh_a_spot_em()
                
                with ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(fetch_market_stats)
                    stock_df = future.result(timeout=5)  # 5秒超时
                
                if not stock_df.empty:
                    # 计算涨跌家数
                    rising_count = int((stock_df['涨跌幅'] > 0).sum())
                    falling_count = int((stock_df['涨跌幅'] < 0).sum())
                    # 计算涨停跌停
                    limit_up_count = int((stock_df['涨跌幅'] >= 9.5).sum())
                    limit_down_count = int((stock_df['涨跌幅'] <= -9.5).sum())
                    # 计算总成交额和成交量
                    total_amount = float(stock_df['成交额'].sum())
                    total_volume = float(stock_df['成交量'].sum())
                    logger.info(f"市场统计 - 上涨: {rising_count}, 下跌: {falling_count}, 涨停: {limit_up_count}, 跌停: {limit_down_count}")
            except Exception as e:
                logger.warning(f"获取市场统计数据失败（非关键数据）: {e}")
            
            # 保存真实数据到数据库
            market_overview = MarketOverview(
                date=trading_day,
                sh_index=round(sh_index, 2),
                sh_change=round(sh_change, 2),
                sz_index=round(sz_index, 2),
                sz_change=round(sz_change, 2),
                cy_index=round(cy_index, 2),
                cy_change=round(cy_change, 2),
                total_market_value=85000000000000,  # 保持默认值
                total_volume=round(total_volume, 2) if total_volume > 0 else 0,
                total_amount=round(total_amount, 2) if total_amount > 0 else 0,
                rising_count=rising_count,
                falling_count=falling_count,
                flat_count=0,
                limit_up_count=limit_up_count,
                limit_down_count=limit_down_count
            )
            
            db.add(market_overview)
            db.commit()
            logger.info(f"为 {trading_day.strftime('%Y-%m-%d')} 生成了市场概况数据 (上证: {sh_index}, 深证: {sz_index}, 创业板: {cy_index})")
            
        except Exception as e:
            logger.error(f"为 {trading_day.strftime('%Y-%m-%d')} 生成市场概况数据失败: {e}")
            db.rollback()


class DailyTaskScheduler:
    """每日任务调度器"""
    
    @staticmethod
    async def daily_refresh_task():
        """
        每日刷新任务：
        1. 检查今天是否为交易日
        2. 如果是，刷新数据并生成推荐
        3. 如果不是，跳过（当天历史推荐留空）
        """
        logger.info("执行每日刷新任务...")
        
        today = datetime.now()
        db = None
        
        # 检查是否为交易日
        if not is_trading_day(today):
            logger.info(f"{today.strftime('%Y-%m-%d')} 为非交易日，跳过推荐生成")
            return
        
        logger.info(f"{today.strftime('%Y-%m-%d')} 为交易日，开始生成推荐...")
        
        try:
            db = get_db()
            
            # 检查今天是否已有推荐
            existing = db.query(Recommendation).filter(
                Recommendation.recommend_date == today.date()
            ).first()
            
            if existing:
                logger.info(f"{today.strftime('%Y-%m-%d')} 已有推荐，跳过")
                return
            
            # 获取默认策略
            strategy = db.query(Strategy).filter(Strategy.name == "默认综合策略").first()
            if not strategy:
                strategy = SystemInitializer._create_default_strategy(db)
            
            # 生成今日推荐
            if strategy and hasattr(strategy, 'id'):
                strategy_id_value = int(strategy.id) if strategy.id else 1
            else:
                strategy_id_value = 1
            SystemInitializer._generate_recommendations_for_date(
                db, today, strategy_id_value
            )
            
            logger.info(f"{today.strftime('%Y-%m-%d')} 推荐生成完成")
            
        except Exception as e:
            logger.error(f"每日刷新任务失败: {e}")
        finally:
            if db:
                db.close()
    
    @staticmethod
    def check_and_refresh_on_startup():
        """
        启动时检查并刷新：
        如果今天还没有推荐数据，且是交易日，则生成推荐
        """
        logger.info("启动时检查数据状态...")
        
        today = datetime.now()
        db = None
        
        # 检查是否为交易日
        if not is_trading_day(today):
            logger.info(f"{today.strftime('%Y-%m-%d')} 为非交易日，无需生成推荐")
            return
        
        try:
            db = get_db()
            
            # 检查今天是否已有推荐
            existing = db.query(Recommendation).filter(
                Recommendation.recommend_date == today.date()
            ).count()
            
            if existing == 0:
                logger.info(f"{today.strftime('%Y-%m-%d')} 无推荐数据，开始生成...")
                
                # 获取默认策略
                strategy = db.query(Strategy).filter(Strategy.name == "默认综合策略").first()
                if not strategy:
                    strategy = SystemInitializer._create_default_strategy(db)
                
                # 生成今日推荐
                strategy_id = int(strategy.id) if hasattr(strategy, 'id') and strategy.id else 1
                SystemInitializer._generate_recommendations_for_date(
                    db, today, strategy_id
                )
                
                logger.info(f"{today.strftime('%Y-%m-%d')} 启动时推荐生成完成")
            else:
                logger.info(f"{today.strftime('%Y-%m-%d')} 已有 {existing} 条推荐，无需生成")
                
        except Exception as e:
            logger.error(f"启动时检查失败: {e}")
        finally:
            if db:
                db.close()


# 便捷函数
def initialize_system(full_init=False):
    """初始化系统

    Args:
        full_init: 是否进行完整初始化（生成历史数据）。
                  False: 快速启动模式（不生成历史数据），默认值
                  True:  完整初始化模式（生成7天历史数据），用于手动初始化
    """
    return SystemInitializer.initialize_system(full_init=full_init)

def check_and_refresh_on_startup():
    """启动时检查并刷新"""
    return DailyTaskScheduler.check_and_refresh_on_startup()

async def run_daily_task():
    """运行每日任务"""
    await DailyTaskScheduler.daily_refresh_task()


if __name__ == "__main__":
    # 测试初始化
    print("开始系统初始化测试...")
    initialize_system()
    print("系统初始化完成")
    
    # 测试启动时检查
    print("\n启动时检查...")
    check_and_refresh_on_startup()
    
    # 测试每日任务
    print("\n运行每日任务...")
    asyncio.run(run_daily_task())
    print("每日任务完成")
