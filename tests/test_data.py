"""
测试数据采集功能
"""
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.data import data_collector

async def test_data_collection():
    """测试数据采集"""
    try:
        print("测试开始...")
        
        # 测试获取股票列表
        print("1. 获取股票列表...")
        stock_list = await data_collector.get_stock_list()
        print(f"获取到 {len(stock_list)} 只股票")
        
        if not stock_list.empty:
            # 显示前5只股票
            print("\n前5只股票:")
            print(stock_list.head().to_string())
            
            # 测试获取实时行情
            stock_codes = stock_list.head(3)['code'].tolist()
            print(f"\n2. 获取前3只股票的实时行情: {stock_codes}")
            
            quotes = await data_collector.get_real_time_quotes(stock_codes)
            if not quotes.empty:
                print("实时行情数据:")
                print(quotes[['code', 'name', 'price', 'change_pct']].to_string())
            
            # 测试获取历史数据
            stock_code = stock_codes[0]
            print(f"\n3. 获取股票 {stock_code} 的历史数据...")
            
            hist_data = await data_collector.get_historical_data(stock_code, days=10)
            if not hist_data.empty:
                print("历史数据:")
                print(hist_data.tail().to_string())
            
            # 测试获取财务数据
            print(f"\n4. 获取股票 {stock_code} 的财务数据...")
            
            financial_data = await data_collector.get_financial_data(stock_code)
            if financial_data:
                print("财务数据:")
                for key, value in financial_data.items():
                    print(f"  {key}: {value}")
        
        print("\n测试完成!")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_data_collection())