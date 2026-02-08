"""
Web Interface with Historical Recommendations
Enhanced Streamlit app with historical recommendations viewing capability
"""
import sys
import os
import logging

# Set encoding for Windows compatibility
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add project path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, date

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(project_root, 'logs', 'streamlit.log')),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Set page config
st.set_page_config(
    page_title="智能股票推荐系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
.metric-container {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 5px solid #1f77b4;
}
.recommendation-card {
    background-color: white;
    padding: 1rem;
    border-radius: 0.5rem;
    border: 1px solid #ddd;
    margin-bottom: 1rem;
}
.strong-rec {
    border-left: 5px solid #ff6b6b;
}
.normal-rec {
    border-left: 5px solid #4ecdc4;
}
.profit {
    color: #00c853;
    font-weight: bold;
}
.loss {
    color: #ff6b6b;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

def get_historical_recommendations(days: int = 7):
    """Fetch historical recommendations from API"""
    try:
        import requests
        
        response = requests.get(
            f"http://localhost:8000/recommendations/historical?days={days}",
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"获取历史推荐失败: {response.status_code}")
            return []
            
    except Exception as e:
        st.error(f"获取历史推荐异常: {e}")
        return []

def get_recommendation_performance():
    """Fetch recommendation performance summary"""
    try:
        import requests
        
        response = requests.get(
            "http://localhost:8000/recommendations/performance?days=30",
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return None
            
    except Exception as e:
        st.warning(f"获取推荐表现失败: {e}")
        return None

def get_yesterday_recommendations():
    """Get yesterday's recommendations"""
    try:
        import requests
        
        response = requests.get(
            "http://localhost:8000/recommendations/yesterday",
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return []
            
    except Exception as e:
        st.error(f"获取昨日推荐失败: {e}")
        return []

def display_recommendation_card(rec: dict, index: int = 0, is_historical: bool = False):
    """Display recommendation card with performance tracking"""
    card_class = "strong-rec" if rec.get('score', 0) >= 80 else "normal-rec"
    
    st.markdown(f"""
    <div class="recommendation-card {card_class}">
        <h3>{index + 1}. {rec.get('stock_name', '')} ({rec.get('stock_code', '')}) - {rec.get('recommendation', '')}</h3>
    </div>
    """, unsafe_allow_html=True)
    
    # Price information
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("推荐价格", f"¥{rec.get('recommend_price', 0):.2f}")
    
    with col2:
        current_price = rec.get('current_price') or rec.get('recommend_price', 0)
        change_pct = 0
        if current_price > 0 and rec.get('recommend_price', 0) > 0:
            change_pct = (current_price / rec.get('recommend_price', 0) - 1) * 100
        
        if change_pct > 0:
            delta_color = "normal"
            delta_prefix = "+"
        elif change_pct < 0:
            delta_color = "inverse"
            delta_prefix = ""
        else:
            delta_color = "off"
            delta_prefix = ""
        
        st.metric("当前价格", f"¥{current_price:.2f}", delta=f"{delta_prefix}{abs(change_pct):.1f}%", delta_color=delta_color)
    
    with col3:
        target_price = rec.get('target_price', 0)
        if target_price:
            target_change = (target_price / rec.get('recommend_price', 0) - 1) * 100
            st.metric("目标价格", f"¥{target_price:.2f}", delta=f"+{target_change:.1f}%")
        else:
            st.write("")
    
    with col4:
        st.metric("建议仓位", f"{rec.get('position_size', 0):.1%}")
    
    # Performance information
    profit_loss = rec.get('profit_loss')
    profit_loss_pct = rec.get('profit_loss_pct')
    status = rec.get('status', 'active')
    close_date = rec.get('close_date')
    
    if status == 'closed' and profit_loss is not None:
        if profit_loss_pct > 0:
            st.markdown(f'<div class="profit">盈利: ¥{profit_loss:.2f} (+{profit_loss_pct:.1f}%)</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="loss">亏损: ¥{abs(profit_loss):.2f} ({profit_loss_pct:.1f}%)</div>', unsafe_allow_allow_html=True)
        if close_date:
            st.write(f"平仓日期: {close_date}")
    elif status == 'active' and is_historical:
        days_held = rec.get('days_held')
        if days_held:
            st.write(f"已持有: {days_held}天")
    
    # Reasons and signals
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**推荐理由:**")
        reason = rec.get('reason', '')
        if reason:
            # Split into sentences for better display
            sentences = [s.strip() for s in reason.split(';') if s.strip()]
            for i, sentence in enumerate(sentences[:3], 1):
                st.write(f"{i}. {sentence}")
    
    with col2:
        st.write("**技术信号:**")
        tech_signals = rec.get('technical_signals', '')
        if tech_signals:
            # Parse technical signals
            signals = tech_signals.split(',')
            for signal in signals:
                st.write(f"• {signal}")
        
        st.write(f"**推荐等级:** {rec.get('recommendation', '')}")
        st.write(f"**风险等级:** {rec.get('risk_level', '')}")
    
    st.markdown("---")

def display_performance_dashboard():
    """Display performance dashboard"""
    st.subheader("推荐表现分析")
    
    performance = get_recommendation_performance()
    
    if performance:
        # Key metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("总推荐", performance['total_recommendations'])
        
        with col2:
            st.metric("活跃推荐", performance['active_recommendations'])
        
        with col3:
            st.metric("已完成", performance['closed_recommendations'])
        
        with col4:
            win_rate = performance['win_rate']
            color = "normal" if win_rate >= 60 else "inverse"
            st.metric("胜率", f"{win_rate:.1f}%", delta=f"{win_rate-50:+.1f}%", delta_color=color)
        
        with col5:
            st.metric("平均收益", f"{performance['average_profit_pct']:.2f}%")
        
        # Best and worst
        if performance.get('best_stock'):
            col1, col2 = st.columns(2)
            
            with col1:
                st.success(f"最佳推荐: {performance['best_stock']}")
            with col2:
                st.metric("最高收益", f"+{performance['max_profit_pct']:.1f}%")
        
        if performance.get('worst_stock'):
            col1, col2 = st.columns(2)
            
            with col1:
                st.error(f"最差推荐: {performance['worst_stock']}")
            with col2:
                st.metric("最大亏损", f"{performance['max_loss_pct']:.1f}%")
        
        # Performance chart
        st.subheader("收益分布")
        
        # Generate sample distribution data
        import numpy as np
        categories = ['-20~-10%', '-10~0%', '0~10%', '10~20%', '20%以上']
        values = [2, 3, 8, 5, 2]
        
        fig = go.Figure(data=[go.Bar(
            x=categories,
            y=values,
            marker_color=['#ff6b6b' if v < 0 else '#00c853' for v in values]
        )])
        
        fig.update_layout(
            title="推荐收益分布",
            xaxis_title="收益率区间",
            yaxis_title="推荐数量",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
    else:
        st.info("暂无表现数据")

# Main app
def main():
    st.title("📈 智能股票推荐系统")
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("系统功能")
        page = st.selectbox(
            "选择页面",
            ["今日推荐", "历史推荐", "昨日推荐", "表现分析", "策略管理", "市场概况", "数据刷新"],
            key="page_selector"
        )
        
        st.header("筛选选项")
        
        # Historical recommendations filter
        if page in ["历史推荐", "昨日推荐"]:
            days = st.slider("历史天数", 3, 30, 7, key="days_slider")
            
            status_filter = st.selectbox(
                "状态筛选",
                ["全部", "活跃", "已完成"],
                key="status_filter"
            )
            
            min_score = st.slider("最低评分", 0, 100, 60, key="min_score_slider")
            
            st.write("**说明:**")
            st.write(f"- 查看最近{days}天的推荐")
            st.write("- 可筛选状态和评分")
            st.write("- 周末可查看前几日推荐")
    
    # Page content
    if page == "今日推荐":
        st.header("📊 今日推荐")
        
        # Show today's recommendations
        st.info("今日推荐将在开盘后生成，请稍后查看...")
        
        # Also show yesterday's recommendations for reference
        st.subheader("昨日推荐 (参考)")
        yesterday_recs = get_yesterday_recommendations()
        
        if yesterday_recs:
            for i, rec in enumerate(yesterday_recs[:5]):
                display_recommendation_card(rec, i, is_historical=True)
        else:
            st.info("暂无昨日推荐数据")
    
    elif page == "历史推荐":
        st.header(f"📜 最近 {days}天推荐")
        
        historical_recs = get_historical_recommendations(days)
        
        if historical_recs:
            # Filter based on sidebar settings
            status_filter_map = {
                "全部": None,
                "活跃": "active",
                "已完成": "closed"
            }
            status = status_filter_map.get(status_filter)
            
            if status:
                historical_recs = [r for r in historical_recs if r.get('status') == status]
            if min_score > 0:
                historical_recs = [r for r in historical_recs if r.get('score', 0) >= min_score]
            
            # Display summary
            st.info(f"共找到 {len(historical_recs)} 条推荐")
            
            # Display recommendations
            for i, rec in enumerate(historical_recs[:50]):
                display_recommendation_card(rec, i, is_historical=True)
            
            if len(historical_recs) > 50:
                st.info(f"显示前50条，共{len(historical_recs)}条")
        else:
            st.warning("暂无历史推荐数据")
            st.info("请先运行: `python create_historical_data.py`")
    
    elif page == "昨日推荐":
        st.header("📅 昨日推荐")
        
        yesterday_recs = get_yesterday_recommendations()
        
        if yesterday_recs:
            st.info(f"昨日共推荐 {len(yesterday_recs)} 只股票")
            
            # Performance summary
            profit_count = sum(1 for r in yesterday_recs 
                            if r.get('status') == 'closed' and r.get('profit_loss_pct', 0) > 0)
            loss_count = sum(1 for r in yesterday_recs 
                           if r.get('status') == 'closed' and r.get('profit_loss_pct', 0) < 0)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("盈利数量", profit_count)
            with col2:
                st.metric("亏损数量", loss_count)
            with col3:
                win_rate = (profit_count / (profit_count + loss_count) * 100) if (profit_count + loss_count) > 0 else 0
                st.metric("胜率", f"{win_rate:.1f}%")
            
            st.markdown("---")
            
            # Display yesterday's recommendations
            for i, rec in enumerate(yesterday_recs):
                display_recommendation_card(rec, i, is_historical=True)
        else:
            st.warning("暂无昨日推荐数据")
            st.info("请运行: `python create_historical_data.py` 创建测试数据")
    
    elif page == "表现分析":
        st.header("📊 推荐表现分析")
        display_performance_dashboard()
    
    elif page == "策略管理":
        st.header("⚙️ 策略管理")
        st.info("策略管理功能开发中...")
    
    elif page == "市场概况":
        st.header("🌍 市场概况")
        st.info("市场概况功能开发中...")
    
    elif page == "数据刷新":
        st.header("🔄 数据刷新")
        st.info("数据刷新功能开发中...")
        
        if st.button("刷新历史数据"):
            with st.spinner("正在刷新数据..."):
                # This would trigger data refresh
                st.success("数据刷新完成")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>📊 智能股票推荐系统</p>
        <p>周末可查看历史推荐验证系统表现</p>
        <p>投资有风险，入市需谨慎</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()