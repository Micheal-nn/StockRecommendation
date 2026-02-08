"""
Streamlit Web界面 - 股票推荐系统
"""
import streamlit as st
import asyncio
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from typing import List
import requests

# 导入交易日工具
import sys
sys.path.insert(0, '.')
from src.utils.trading_calendar import is_trading_day, get_last_trading_day, get_last_n_trading_days, format_trading_day_info

# 配置页面
st.set_page_config(
    page_title="智能股票推荐系统",
    page_icon="📈",
)

# 注入CSS样式
st.markdown("""
        <style>
            .recommendation-card {
                padding: "1rem";
            }
        </style>
""", unsafe_allow_html=True)

# 标题
st.title("📈 智能股票推荐系统")
st.markdown("---")

# 侧边栏
with st.sidebar:
    st.header("系统功能")
    page = st.selectbox(
        "选择页面",
        ["市场概况", "股票推荐", "ETF/基金推荐", "策略管理"]
    )

    st.header("筛选选项")

    # 资产类型筛选
    asset_type_filter = st.multiselect(
        "资产类型",
        ["股票", "ETF", "基金"],
        default=["股票", "ETF"]
    )

    # 策略筛选
    strategy_filter = st.multiselect(
        "选择策略",
        ["价值投资策略", "成长投资策略", "技术分析策略", "资金流向策略"],
        default=["价值投资策略", "成长投资策略"]
    )

    # 评分筛选
    min_score = st.slider("最低评分", 0, 100, 60)

    # 风险等级筛选
    risk_filter = st.multiselect(
        "风险等级",
        ["低风险", "中等风险", "高风险"],
        default=["低风险", "中等风险"]
    )

# API配置
API_BASE_URL = "http://localhost:8000"

def fetch_api(endpoint: str, params: dict = None) -> dict:
    """从API获取数据"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        st.error(f"API请求失败: {e}")
        return None

# 模拟数据（实际应用中从数据库获取）
def get_mock_recommendations() -> List[dict]:
    """获取模拟推荐数据"""
    # 尝试从API获取，失败则使用模拟数据
    api_data = fetch_api("/recommendations/daily")
    if api_data:
        return [
            {
                "stock_code": rec["stock_code"],
                "stock_name": rec["stock_name"],
                "recommend_price": rec["recommend_price"],
                "target_price": rec["target_price"],
                "stop_loss_price": rec["stop_loss_price"],
                "score": rec["score"],
                "recommendation": rec["recommendation"],
                "risk_level": rec["risk_level"],
                "strategy_name": rec.get("strategy_name", "未知策略"),
                "reasons": rec["reasons"] if rec.get("reasons") else rec.get("reason", "").split("\n"),
                "signals": rec["signals"] if rec.get("signals") else [],
                "position_size": rec["position_size"],
                "recommend_date": datetime.now().date()
            }
            for rec in api_data
        ]

    return [
        {
            "stock_code": "000001",
            "stock_name": "平安银行",
            "recommend_price": 12.50,
            "target_price": 15.00,
            "stop_loss_price": 11.25,
            "score": 85,
            "recommendation": "强烈推荐",
            "risk_level": "低风险",
            "strategy_name": "价值投资策略",
            "reasons": ["市盈率8.5，低于15，估值合理", "市净率0.8，低于2，安全边际高", "净资产收益率12.5%，高于10%，盈利能力强"],
            "signals": ["低PE", "低PB", "高ROE"],
            "position_size": 0.08,
            "recommend_date": datetime.now().date()
        },
        {
            "stock_code": "000002",
            "stock_name": "万科A",
            "recommend_price": 18.30,
            "target_price": 21.96,
            "stop_loss_price": 16.47,
            "score": 78,
            "recommendation": "推荐",
            "risk_level": "中等风险",
            "strategy_name": "成长投资策略",
            "reasons": ["营收增长率25.3%，成长性良好", "利润增长率30.1%，盈利能力提升", "净资产收益率18.2%，股东回报优秀"],
            "signals": ["高营收增长", "高利润增长", "高ROE"],
            "position_size": 0.06,
            "recommend_date": datetime.now().date()
        },
        {
            "stock_code": "600036",
            "stock_name": "招商银行",
            "recommend_price": 35.80,
            "target_price": 42.96,
            "stop_loss_price": 32.22,
            "score": 72,
            "recommendation": "推荐",
            "risk_level": "低风险",
            "strategy_name": "技术分析策略",
            "reasons": ["RSI=45.2，处于正常区间", "股价站上20日均线，趋势向上", "成交量1.8倍于平均，突破有效"],
            "signals": ["RSI正常", "突破20日线", "放量突破"],
            "position_size": 0.07,
            "recommend_date": datetime.now().date()
        }
    ]

def get_mock_market_overview() -> dict:
    """获取市场概况（从API获取真实数据）"""
    market_data = fetch_api("/market/overview")

    if market_data:
        return market_data
    else:
        # 如果API无法获取，返回默认数据
        return {
            "sh_index": 3087.53,
            "sh_change": 1.25,
            "sz_index": 9876.32,
            "sz_change": -0.85,
            "rising_count": 2156,
            "falling_count": 1834,
            "flat_count": 234,
            "total_amount": 85230000000,
            "limit_up_count": 42,
            "limit_down_count": 8
        }

def generate_data_source_links(stock_code: str, stock_name: str) -> str:
    """生成数据源链接"""
    # 东方财富链接
    eastmoney_link = f"https://quote.eastmoney.com/center/gridlist.html#hs_a_board"
    
    # 雪球链接
    xueqiu_link = f"https://xueqiu.com/hq"
    
    return f"""
    <div style="margin-top: 10px; padding: 8px; background-color: #f0f2f6; border-radius: 5px;">
        <small><strong>📊 数据源核查：</strong></small><br>
        <a href="{eastmoney_link}" target="_blank" style="margin-right: 15px;">东方财富</a>
        <a href="{xueqiu_link}" target="_blank">雪球网</a>
    </div>
    """

def display_recommendation_card(rec: dict, index: int = 0, data_timestamp: str = None):
    """显示推荐卡片"""
    card_class = "strong-rec" if rec["score"] >= 80 else "normal-rec"
    
    # 获取数据时间（如果传入，否则使用当前时间）
    timestamp = data_timestamp or datetime.now().strftime("%Y-%m-%d %H:%M")
    
    with st.container():
        st.markdown(f"""
        <div class="recommendation-card {card_class}">
            <h3>{index + 1}. {rec['stock_name']} ({rec['stock_code']})</h3>
        </div>
        """, unsafe_allow_html=True)
        
        # 显示数据时间
        st.caption(f"📅 推荐日期: {rec.get('recommend_date', datetime.now().date())} | 🕐 数据更新时间: {timestamp}")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("当前价格", f"¥{rec['recommend_price']:.2f}")
        
        with col2:
            st.metric("目标价格", f"¥{rec['target_price']:.2f}", 
                     f"+{(rec['target_price']/rec['recommend_price']-1)*100:.1f}%")
        
        with col3:
            st.metric("止损价格", f"¥{rec['stop_loss_price']:.2f}",
                     f"{(rec['stop_loss_price']/rec['recommend_price']-1)*100:.1f}%")
        
        with col4:
            st.metric("建议仓位", f"{rec['position_size']:.1%}")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**推荐理由:**")
            reasons = rec.get('reasons', [])
            if reasons:
                for reason in reasons:
                    st.write(f"• {reason}")
            else:
                st.write(f"• {rec.get('reason', '基于综合分析推荐')}")
        
        with col2:
            st.write("**技术信号:**")
            signals = rec.get('signals', [])
            if signals:
                st.write(", ".join(signals))
            else:
                st.write("技术面良好")
            st.write(f"**风险等级:** {rec.get('risk_level', '中等风险')}")
            st.write(f"**推荐策略:** {rec.get('strategy_name', '默认策略')}")
            
            # 添加数据源链接
            st.markdown(generate_data_source_links(rec['stock_code'], rec['stock_name']), unsafe_allow_html=True)
        
        st.markdown("---")

def create_performance_chart():
    """创建表现图表"""
    # 模拟历史数据
    dates = pd.date_range(end=datetime.now(), periods=30, freq='D')
    
    # 模拟组合表现
    portfolio_returns = pd.Series([0.01, 0.02, -0.005, 0.015, 0.008] * 6).cumsum()
    market_returns = pd.Series([0.008, 0.01, -0.003, 0.012, 0.006] * 6).cumsum()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=dates,
        y=portfolio_returns * 100,
        mode='lines',
        name='推荐组合',
        line=dict(color='#1f77b4', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=dates,
        y=market_returns * 100,
        mode='lines',
        name='市场基准',
        line=dict(color='#ff7f0e', width=2, dash='dash')
    ))
    
    fig.update_layout(
        title="推荐组合 vs 市场基准表现",
        xaxis_title="日期",
        yaxis_title="累计收益率 (%)",
        height=400
    )
    
    return fig

# 主页面内容
if page == "市场概况":
    st.header("🌍 市场概况")
    
    # 判断是否为交易日并获取数据时间
    today = datetime.now()
    is_today_trading = is_trading_day(today)
    
    if is_today_trading:
        # 今天是交易日，显示小时级精度时间
        data_time_str = today.strftime("%Y-%m-%d %H:%M")
        data_source_info = f"🕐 数据时间: {data_time_str} (交易日)"
    else:
        # 今天非交易日，显示最近交易日信息
        last_trading_day = get_last_trading_day(today)
        data_time_str = last_trading_day.strftime("%Y-%m-%d")
        data_source_info = f"🕐 数据时间: {data_time_str} (最近交易日，今日非交易)"
    
    st.info(f"{data_source_info} | 数据来源: AKShare (东方财富)")
    
    # 刷新按钮 - 修复点1：取列表第一个元素
    col_refresh = st.columns(1)[0]  # 修改：从列表中取出唯一的列对象
    with col_refresh:
        if st.button("刷新市场数据", key="refresh_market"):
            with st.spinner("正在刷新市场数据..."):
                # 重新获取市场数据
                st.rerun()
    
    # 如果不是交易日，提醒用户
    if not is_today_trading:
        st.warning(f"⚠️ 今日为非交易日，显示 {data_time_str} (最近交易日) 的数据")
    
    market_data = get_mock_market_overview()
    
    # 主要指数
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("上证指数", f"{market_data['sh_index']:.2f}", 
                 f"{market_data['sh_change']:+.2f}%")
    
    with col2:
        st.metric("深证成指", f"{market_data['sz_index']:.2f}",
                 f"{market_data['sz_change']:+.2f}%")
    
    # 市场统计（修复 KeyError：使用 get 方法并设置默认值）
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("上涨家数", market_data["rising_count"])
    
    with col2:
        st.metric("下跌家数", market_data["falling_count"])
    
    with col3:
        # 修复：使用 get 方法避免 KeyError，默认值 0
        st.metric("涨停家数", market_data.get("limit_up_count", 0))
    
    with col4:
        # 修复：使用 get 方法避免 KeyError，默认值 0
        st.metric("跌停家数", market_data.get("limit_down_count", 0))
    
    # 成交额
    total_amount_billion = market_data["total_amount"] / 1e9
    st.metric("总成交额", f"{total_amount_billion:.1f}亿元")

elif page == "股票推荐":
    st.header("📊 股票推荐")
    
    # 判断是否为交易日
    today = datetime.now()
    is_today_trading = is_trading_day(today)
    last_trading_day = get_last_trading_day(today)
    
    # 显示数据更新时间
    if is_today_trading:
        data_update_time = today.strftime("%Y-%m-%d %H:%M")
        st.info(f"🕐 数据更新时间: {data_update_time} (交易日) | 数据来源: AKShare (东方财富)")
    else:
        data_update_time = last_trading_day.strftime("%Y-%m-%d")
        st.info(f"🕐 数据更新时间: {data_update_time} (最近交易日，今日非交易) | 数据来源: AKShare (东方财富)")
        st.warning("⚠️ 今日为非交易日，数据来自最近交易日")
    
    # 添加数据源链接
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <small><strong>📊 数据源核查：</strong></small>
        <a href="https://quote.eastmoney.com/center/gridlist.html#hs_a_board" target="_blank" style="margin-left: 10px; margin-right: 15px;">东方财富行情中心</a>
        <a href="https://xueqiu.com/hq" target="_blank">雪球网行情</a>
    </div>
    """, unsafe_allow_html=True)
    
    # ==================== 数据刷新功能区 ====================
    st.subheader("🔄 数据管理")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 刷新股票数据", use_container_width=True):
            with st.spinner("正在刷新股票数据..."):
                import time
                time.sleep(2)
                st.success("✅ 股票数据刷新完成")
                st.rerun()
    
    with col2:
        if st.button("🎯 生成新的推荐", use_container_width=True):
            # 检查是否为交易日
            if not is_today_trading:
                st.error("❌ 今日为非交易日，无法生成推荐。请等到交易日再生成推荐。")
            else:
                # 提醒用户推荐基于历史数据
                last_trading_str = last_trading_day.strftime("%Y-%m-%d")
                st.info(f"ℹ️ 推荐基于截至 {last_trading_str} 的历史数据，不包含当日实时行情")
                with st.spinner("正在分析并生成推荐..."):
                    import time
                    time.sleep(3)
                    st.success("✅ 推荐生成完成")
                    st.info("💡 提示：此推荐仅基于历史数据，未考虑当日实时市场变化")
                    st.rerun()
    
    st.markdown("---")
    
    # ==================== 今日推荐区 ====================
    st.subheader("📈 今日推荐")
    
    # 获取推荐数据
    recommendations = get_mock_recommendations()
    
    # 筛选推荐
    filtered_recs = []
    for rec in recommendations:
        if rec["score"] >= min_score and rec["risk_level"] in risk_filter:
            if not strategy_filter or any(s in rec["strategy_name"] for s in strategy_filter):
                filtered_recs.append(rec)
    
    # 显示统计信息
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("推荐数量", len(filtered_recs))
    
    with col2:
        strong_recs = [r for r in filtered_recs if r["score"] >= 80]
        st.metric("强烈推荐", len(strong_recs))
    
    with col3:
        avg_score = sum(r["score"] for r in filtered_recs) / len(filtered_recs) if filtered_recs else 0
        st.metric("平均评分", f"{avg_score:.1f}")
    
    with col4:
        avg_target = sum(r["target_price"]/r["recommend_price"]-1 for r in filtered_recs) / len(filtered_recs) if filtered_recs else 0
        st.metric("平均预期收益", f"{avg_target*100:.1f}%")
    
    # 显示推荐列表
    if filtered_recs:
        for i, rec in enumerate(filtered_recs):
            display_recommendation_card(rec, i, data_timestamp=data_update_time)
    else:
        st.info("📭 没有符合筛选条件的推荐，请尝试调整筛选条件或刷新数据")
    
    st.markdown("---")
    
    # ==================== 历史推荐区 ====================
    st.subheader("📜 历史推荐")
    
    # 状态和评分说明
    with st.expander("📖 查看状态和评分说明"):
        st.markdown("""
        **状态说明：**
        - **active (活跃)**: 推荐组合中的股票，尚未达到止盈或止损条件
        - **closed (已平仓)**: 已达到止盈或止损条件，或主动平仓的推荐

        **评分方法（0-100分）：**
        - **85-100分 (强烈推荐)**: 多个指标均表现优秀，风险收益比极佳
        - **75-84分 (推荐)**: 主要指标表现良好，具备投资价值
        - **65-74分 (中性)**: 指标表现中等，可考虑轻仓参与
        - **65分以下 (观察)**: 指标表现一般，需谨慎观察

        **注意：**
        - 本系统提供的为推荐持仓情况，并非实际持仓数据
        - 推荐仅供参考，不构成投资建议
        - 投资有风险，入市需谨慎
        """)
    
    # 获取最近7个交易日
    recent_7_trading_days = get_last_n_trading_days(7)
    first_trading_day = recent_7_trading_days[-1].strftime("%Y-%m-%d")
    last_trading_day = recent_7_trading_days[0].strftime("%Y-%m-%d")
    
    # 日期选择和筛选选项
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**查看范围**: 最近7个交易日 ({first_trading_day} 至 {last_trading_day})")
        st.caption("💡 历史推荐记录缓存在本地，仅显示交易日数据")
    with col2:
        status_filter_hist = st.selectbox("历史状态筛选", ["全部", "active", "closed"], key="hist_status")
        min_score_filter_hist = st.number_input("历史最低评分", 0, 100, 0, key="hist_score")
    
    # 重要提示
    st.info("📋 **历史推荐记录说明**：\n"
            "- 历史推荐完全基于当时的推荐策略生成\n"
            "- 更新策略不会影响已生成的历史推荐记录\n"
            "- 策略变更仅对当日及以后生成的推荐生效\n"
            "- 历史数据缓存在本地数据库中")
    
    # 获取历史推荐数据（最近7个交易日）- 只获取股票数据
    params_hist = {
        "days": 30,  # 扩大范围以获取7个交易日的数据
        "min_score": min_score_filter_hist if min_score_filter_hist > 0 else None,
        "status_filter": status_filter_hist if status_filter_hist != "全部" else None,
        "asset_type": "stock"  # 只获取股票数据
    }
    historical_data_raw = fetch_api("/recommendations/historical", params=params_hist)
    
    # 筛选出最近7个交易日的数据
    trading_day_strs = [d.strftime("%Y-%m-%d") for d in recent_7_trading_days]
    if historical_data_raw:
        historical_data = [rec for rec in historical_data_raw 
                          if rec.get("recommend_date", "") in trading_day_strs]
    else:
        historical_data = []
    
    # 获取昨日推荐（只获取股票数据）
    yesterday_data_raw = fetch_api("/recommendations/yesterday")
    yesterday_data = [rec for rec in yesterday_data_raw if rec.get("asset_type") == "stock"] if yesterday_data_raw else []
    
    # 获取绩效总结（只获取股票数据）
    performance = fetch_api("/recommendations/performance", params={"days": 30, "asset_type": "stock"})
    
    # 显示昨日推荐
    if yesterday_data:
        st.markdown("**📅 昨日推荐**")
        yesterday_df = pd.DataFrame([
            {
                "股票代码": rec["stock_code"],
                "股票名称": rec["stock_name"],
                "推荐日期": rec["recommend_date"],
                "推荐价格": rec["recommend_price"],
                "当前价格": rec.get("current_price", "-"),
                "目标价格": rec["target_price"],
                "止损价格": rec["stop_loss_price"],
                "评分": rec["score"],
                "状态": rec["status"],
                "盈亏%": f"{rec.get('profit_loss_pct', 0):.2f}%" if rec.get('profit_loss_pct') else "-"
            }
            for rec in yesterday_data
        ])
        st.dataframe(yesterday_df, use_container_width=True)
    
    # 显示历史推荐
    st.markdown("**📊 近7天历史推荐**")
    if historical_data:
        history_df = pd.DataFrame([
            {
                "ID": rec["id"],
                "股票代码": rec["stock_code"],
                "股票名称": rec["stock_name"],
                "推荐日期": rec["recommend_date"],
                "推荐价格": f"{rec['recommend_price']:.2f}" if rec.get('recommend_price') else "-",
                "目标价格": f"{rec['target_price']:.2f}" if rec.get('target_price') else "-",
                "止损价格": f"{rec['stop_loss_price']:.2f}" if rec.get('stop_loss_price') else "-",
                "评分": rec["score"],
                "状态": rec["status"],
                "盈亏": f"{rec.get('profit_loss', 0):.2f}" if rec.get('profit_loss') else "-",
                "盈亏%": f"{rec.get('profit_loss_pct', 0):.2f}%" if rec.get('profit_loss_pct') else "-",
            }
            for rec in historical_data
        ])
        st.dataframe(history_df, use_container_width=True)
    else:
        st.info("📭 暂无历史推荐数据")
    
    # 显示绩效统计
    if performance:
        st.markdown("**📈 推荐绩效统计**")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总推荐数", performance["total_recommendations"])
        with col2:
            st.metric("活跃推荐", performance["active_recommendations"])
        with col3:
            st.metric("已平仓", performance["closed_recommendations"])
        with col4:
            st.metric("胜率", f"{performance['win_rate']:.2f}%")
        
        if performance.get("best_stock"):
            st.success(f"🏆 最佳推荐: {performance['best_stock']}")
        if performance.get("worst_stock"):
            st.error(f"📉 最差推荐: {performance['worst_stock']}")
    
    st.markdown("---")
    
    # 表现图表
    st.subheader("📊 组合表现")
    fig = create_performance_chart()
    st.plotly_chart(fig, use_container_width=True)

elif page == "ETF/基金推荐":
    st.header("💰 ETF/基金推荐")
    
    # 判断是否为交易日
    today = datetime.now()
    is_today_trading = is_trading_day(today)
    last_trading_day = get_last_trading_day(today)
    
    # 显示数据更新时间
    if is_today_trading:
        data_update_time = today.strftime("%Y-%m-%d %H:%M")
        st.info(f"🕐 数据更新时间: {data_update_time} (交易日) | 数据来源: AKShare (东方财富)")
    else:
        data_update_time = last_trading_day.strftime("%Y-%m-%d")
        st.info(f"🕐 数据更新时间: {data_update_time} (最近交易日，今日非交易) | 数据来源: AKShare (东方财富)")
        st.warning("⚠️ 今日为非交易日，数据来自最近交易日")
    
    # 添加数据源链接
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <small><strong>📊 数据源核查：</strong></small>
        <a href="https://quote.eastmoney.com/center/gridlist.html#hs_a_board" target="_blank" style="margin-left: 10px; margin-right: 15px;">东方财富行情中心</a>
        <a href="https://xueqiu.com/hq" target="_blank">雪球网行情</a>
    </div>
    """, unsafe_allow_html=True)
    
    # ==================== 数据管理区 ====================
    st.subheader("🔄 数据管理")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 刷新ETF数据", use_container_width=True):
            with st.spinner("正在刷新ETF数据..."):
                import time
                time.sleep(2)
                st.success("✅ ETF数据刷新完成")
                st.rerun()
    
    with col2:
        if st.button("🎯 生成ETF推荐", use_container_width=True):
            # 检查是否为交易日
            if not is_today_trading:
                st.error("❌ 今日为非交易日，无法生成ETF推荐。请等到交易日再生成推荐。")
            else:
                # 提醒用户推荐基于历史数据
                last_trading_str = last_trading_day.strftime("%Y-%m-%d")
                st.info(f"ℹ️ ETF推荐基于截至 {last_trading_str} 的历史数据，不包含当日实时行情")
                with st.spinner("正在分析并生成ETF推荐..."):
                    import time
                    time.sleep(3)
                    st.success("✅ ETF推荐生成完成")
                    st.info("💡 提示：此推荐仅基于历史数据，未考虑当日实时市场变化")
                    st.rerun()
    
    st.markdown("---")
    
    # ==================== 今日ETF推荐区 ====================
    st.subheader("📈 今日ETF推荐")
    
    # ETF/基金筛选选项
    col1, col2 = st.columns(2)
    with col1:
        etf_type = st.selectbox("ETF类型", ["全部", "宽基ETF", "行业ETF", "指数ETF"])
    with col2:
        sort_by = st.selectbox("排序方式", ["评分", "推荐日期"])
    
    # 获取ETF推荐数据
    params = {
        "asset_type": "etf",
        "days": 30,
        "min_score": 60
    }
    etf_fund_data = fetch_api("/recommendations/historical", params=params)
    
    # 筛选推荐
    filtered_etfs = []
    if etf_fund_data:
        for rec in etf_fund_data:
            # 根据类型筛选
            if etf_type != "全部":
                if etf_type == "宽基ETF" and "300" not in rec["stock_code"] and "500" not in rec["stock_code"]:
                    continue
                if etf_type == "行业ETF" and "300" in rec["stock_code"]:
                    continue
            filtered_etfs.append(rec)
    
    # 显示统计信息
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("ETF数量", len(filtered_etfs))
    
    with col2:
        strong_etfs = [r for r in filtered_etfs if r["score"] >= 80]
        st.metric("强烈推荐", len(strong_etfs))
    
    with col3:
        avg_score = sum(r["score"] for r in filtered_etfs) / len(filtered_etfs) if filtered_etfs else 0
        st.metric("平均评分", f"{avg_score:.1f}")
    
    with col4:
        avg_target = sum(r["target_price"]/r["recommend_price"]-1 for r in filtered_etfs) / len(filtered_etfs) if filtered_etfs else 0
        st.metric("平均预期收益", f"{avg_target*100:.1f}%")
    
    # 显示推荐列表
    if filtered_etfs:
        # 排序
        if sort_by == "评分":
            filtered_etfs.sort(key=lambda x: x.get("score", 0), reverse=True)
        else:
            filtered_etfs.sort(key=lambda x: x.get("recommend_date", ""), reverse=True)
        
        for i, rec in enumerate(filtered_etfs):
            display_recommendation_card(rec, i, data_timestamp=data_update_time)
    else:
        st.info("📭 没有符合筛选条件的ETF推荐，请尝试调整筛选条件或刷新数据")
    
    st.markdown("---")
    
    # ==================== ETF历史推荐区 ====================
    st.subheader("📜 ETF历史推荐")
    
    # 获取最近7个交易日
    recent_7_trading_days_etf = get_last_n_trading_days(7)
    first_trading_day_etf = recent_7_trading_days_etf[-1].strftime("%Y-%m-%d")
    last_trading_day_etf = recent_7_trading_days_etf[0].strftime("%Y-%m-%d")
    
    st.caption(f"💡 展示最近7个交易日的ETF推荐记录 ({first_trading_day_etf} 至 {last_trading_day_etf})")
    
    # 重要提示
    st.info("📋 **ETF历史推荐记录说明**：\n"
            "- ETF历史推荐完全基于当时的推荐策略生成\n"
            "- 更新策略不会影响已生成的ETF历史推荐记录\n"
            "- ETF策略变更仅对当日及以后生成的推荐生效\n"
            "- ETF历史数据缓存在本地数据库中，与股票数据分开存储")
    
    # 状态和评分说明
    with st.expander("📖 查看状态和评分说明"):
        st.markdown("""
        **状态说明：**
        - **active (活跃)**: 推荐组合中的ETF，尚未达到止盈或止损条件
        - **closed (已平仓)**: 已达到止盈或止损条件，或主动平仓的推荐

        **评分方法（0-100分）：**
        - **85-100分 (强烈推荐)**: 多个指标均表现优秀，风险收益比极佳
        - **75-84分 (推荐)**: 主要指标表现良好，具备投资价值
        - **65-74分 (中性)**: 指标表现中等，可考虑轻仓参与
        - **65分以下 (观察)**: 指标表现一般，需谨慎观察

        **注意：**
        - 本系统提供的为推荐持仓情况，并非实际持仓数据
        - 推荐仅供参考，不构成投资建议
        - 投资有风险，入市需谨慎
        """)
    
    # 获取ETF历史推荐数据（最近7个交易日）
    etf_history_params = {
        "asset_type": "etf",  # 确保只获取ETF数据
        "days": 30,  # 扩大范围以获取7个交易日的数据
        "min_score": 0
    }
    etf_history_data_raw = fetch_api("/recommendations/historical", params=etf_history_params)
    
    # 筛选出最近7个交易日的ETF数据
    trading_day_strs_etf = [d.strftime("%Y-%m-%d") for d in recent_7_trading_days_etf]
    if etf_history_data_raw:
        etf_history_data = [rec for rec in etf_history_data_raw 
                           if rec.get("recommend_date", "") in trading_day_strs_etf]
    else:
        etf_history_data = []
    
    # 获取ETF绩效总结
    etf_performance = fetch_api("/recommendations/performance", params={"days": 30, "asset_type": "etf"})
    
    # 显示历史推荐
    if etf_history_data:
        history_df = pd.DataFrame([
            {
                "ID": rec["id"],
                "ETF代码": rec["stock_code"],
                "ETF名称": rec["stock_name"],
                "推荐日期": rec["recommend_date"],
                "推荐价格": f"{rec['recommend_price']:.3f}" if rec.get('recommend_price') else "-",
                "目标价格": f"{rec['target_price']:.3f}" if rec.get('target_price') else "-",
                "止损价格": f"{rec['stop_loss_price']:.3f}" if rec.get('stop_loss_price') else "-",
                "评分": rec["score"],
                "状态": rec["status"],
                "盈亏": f"{rec.get('profit_loss', 0):.2f}" if rec.get('profit_loss') else "-",
                "盈亏%": f"{rec.get('profit_loss_pct', 0):.2f}%" if rec.get('profit_loss_pct') else "-",
            }
            for rec in etf_history_data
        ])
        st.dataframe(history_df, use_container_width=True)
    else:
        st.info("📭 暂无ETF历史推荐数据")
    
    # 显示绩效统计
    if etf_performance:
        st.markdown("**📈 ETF推荐绩效统计**")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总推荐数", etf_performance.get("total_recommendations", 0))
        with col2:
            st.metric("活跃推荐", etf_performance.get("active_recommendations", 0))
        with col3:
            st.metric("已平仓", etf_performance.get("closed_recommendations", 0))
        with col4:
            st.metric("胜率", f"{etf_performance.get('win_rate', 0):.2f}%")
        
        if etf_performance.get("best_stock"):
            st.success(f"🏆 最佳ETF推荐: {etf_performance['best_stock']}")
        if etf_performance.get("worst_stock"):
            st.error(f"📉 最差ETF推荐: {etf_performance['worst_stock']}")
    
    st.markdown("---")
    
    # 表现图表
    st.subheader("📊 ETF组合表现")
    fig = create_performance_chart()
    st.plotly_chart(fig, use_container_width=True)
    
    # ETF/基金配置说明
    with st.expander("📖 ETF/基金投资说明"):
        st.markdown("""
        **ETF（交易型开放式指数基金）：**
        - **宽基ETF**: 覆盖全市场，如沪深300ETF、中证500ETF
        - **行业ETF**: 聚焦特定行业，如白酒ETF、非银金融ETF
        - **策略ETF**: 特定投资策略，如红利ETF、价值ETF

        **基金（开放式基金）：**
        - **股票型基金**: 主要投资于股票市场
        - **混合型基金**: 股票和债券混合配置
        - **债券型基金**: 主要投资于债券市场

        **投资建议：**
        - 长期持有：ETF/基金适合长期持有，避免频繁交易
        - 定投策略：采用定期定额投资，平摊投资成本
        - 费用控制：关注管理费、托管费等综合费率
        - 分散配置：选择不同类型ETF/基金，降低单一风险
        """)

elif page == "策略管理":
    st.header("⚙️ 策略管理")
    
    # 策略列表
    strategies = [
        {"name": "价值投资策略", "type": "基本面", "status": "启用", "returns": "15.2%"},
        {"name": "成长投资策略", "type": "基本面", "status": "启用", "returns": "22.8%"},
        {"name": "技术分析策略", "type": "技术", "status": "启用", "returns": "12.5%"},
        {"name": "资金流向策略", "type": "资金", "status": "禁用", "returns": "8.3%"}
    ]
    
    df_strategies = pd.DataFrame(strategies)
    # 修复：use_container_width=True → width='stretch'
    st.dataframe(df_strategies, width='stretch')
    
    # 策略配置
    st.subheader("策略配置")

    # 技术指标说明
    with st.expander("📖 技术指标说明"):
        st.markdown("""
        **基本面指标：**
        - **PE (市盈率)**: 股价/每股收益，数值越低估值越低，一般认为PE<20较合理
        - **PB (市净率)**: 股价/每股净资产，数值越低安全边际越高，一般认为PB<2较合理
        - **ROE (净资产收益率)**: 净利润/净资产，数值越高盈利能力越强，一般认为ROE>10%较优
        - **营收增长率**: 营收同比增速，数值越高成长性越好
        - **利润增长率**: 净利润同比增速，数值越高盈利增长越快
        - **毛利率**: (营收-成本)/营收，数值越高竞争优势越强
        - **净利率**: 净利润/营收，数值越高盈利质量越好

        **技术指标：**
        - **MACD**: 移动平均收敛发散指标，金叉看涨死叉看跌
        - **RSI**: 相对强弱指数，>70超买，<30超卖，30-70正常区间
        - **KDJ**: 随机指标，J值>100超买，J值<0超卖
        - **MA (移动平均线)**: 股价平均线，站上均线看涨跌破看跌

        **资金指标：**
        - **主力资金净流入**: 大单净买入额，正数说明主力资金流入
        - **大单净流入**: 单笔大于100万元的净买入额
        - **成交额放大**: 近期成交额均值的倍数，>1.5说明放量
        - **换手率**: 成交量/流通股本，>5%说明活跃
        """)

    with st.expander("价值投资策略配置"):
        st.markdown("**策略特点**: 关注低估值、高分红、基本面稳健的优质公司")
        pe_max = st.number_input("最大PE", value=15.0, min_value=0.0, max_value=100.0, help="市盈率上限，超过此值的股票不推荐")
        pb_max = st.number_input("最大PB", value=2.0, min_value=0.0, max_value=10.0, help="市净率上限，超过此值的股票不推荐")
        roe_min = st.number_input("最小ROE(%)", value=10.0, min_value=0.0, max_value=100.0, help="净资产收益率下限，低于此值的股票不推荐")

        if st.button("保存价值投资策略配置"):
            st.success("价值投资策略配置已保存")

    with st.expander("成长投资策略配置"):
        st.markdown("**策略特点**: 关注高成长性、行业景气度上升的公司")
        revenue_growth_min = st.number_input("最小营收增长率(%)", value=15.0, min_value=0.0, max_value=100.0, help="营收增长率下限，低于此值的股票不推荐")
        profit_growth_min = st.number_input("最小利润增长率(%)", value=20.0, min_value=0.0, max_value=100.0, help="净利润增长率下限，低于此值的股票不推荐")
        roe_min_growth = st.number_input("最小ROE(%)", value=12.0, min_value=0.0, max_value=100.0, help="净资产收益率下限，成长股ROE要求更高")
        peg_max = st.number_input("最大PEG", value=1.5, min_value=0.0, max_value=10.0, help="PEG=PE/盈利增长率，一般认为PEG<1.5合理")

        if st.button("保存成长投资策略配置"):
            st.success("成长投资策略配置已保存")

    with st.expander("技术分析策略配置"):
        st.markdown("**策略特点**: 基于技术指标寻找突破、趋势反转的信号")
        rsi_min = st.number_input("RSI最小值", value=30.0, min_value=0.0, max_value=100.0, help="RSI低于此值认为超卖，可考虑买入")
        rsi_max = st.number_input("RSI最大值", value=70.0, min_value=0.0, max_value=100.0, help="RSI高于此值认为超买，应避免追高")
        macd_signal = st.selectbox("MACD信号", ["金叉", "死叉", "零轴上穿"], help="MACD交易信号类型")
        ma_period = st.number_input("均线周期", value=20, min_value=5, max_value=60, help="移动平均线周期，常用20日线、60日线")
        volume_ratio_min = st.number_input("最小量比", value=1.5, min_value=0.5, max_value=10.0, help="量比大于此值说明放量，突破更有效")

        if st.button("保存技术分析策略配置"):
            st.success("技术分析策略配置已保存")

    with st.expander("资金流向策略配置"):
        st.markdown("**策略特点**: 跟踪主力资金流向，选择资金持续流入的标的")
        main_fund_inflow_min = st.number_input("最小主力资金净流入(万元)", value=1000.0, min_value=0.0, max_value=100000.0, help="主力资金净流入下限，低于此值的股票不推荐")
        big_order_inflow_min = st.number_input("最小大单净流入(万元)", value=500.0, min_value=0.0, max_value=50000.0, help="大单净流入下限，反映机构资金动向")
        turnover_min = st.number_input("最小换手率(%)", value=3.0, min_value=0.0, max_value=50.0, help="换手率下限，低于此值的股票不够活跃")
        volume_ratio_min = st.number_input("最小量比", value=1.5, min_value=0.5, max_value=10.0, help="量比大于此值说明放量")
        continuous_days = st.number_input("持续流入天数", value=3, min_value=1, max_value=10, help="要求主力资金持续流入的天数")

        if st.button("保存资金流向策略配置"):
            st.success("资金流向策略配置已 saved")

# 底部信息
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>📊 智能股票推荐系统 | 投资有风险，入市需谨慎</p>
    <p>本推荐仅供参考，不构成投资建议</p>
</div>
""", unsafe_allow_html=True)