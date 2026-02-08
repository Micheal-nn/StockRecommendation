"""
交易日期工具模块
用于判断交易日、获取最近交易日等
"""
from datetime import datetime, timedelta
import calendar
from typing import Optional, List

def is_trading_day(date: Optional[datetime] = None) -> bool:
    """
    判断指定日期是否为交易日
    交易日：周一到周五，排除法定节假日（简化版，仅判断周末）
    """
    if date is None:
        date = datetime.now()
    
    # 周末不是交易日
    if date.weekday() >= 5:  # 5=周六, 6=周日
        return False
    
    # TODO: 可以添加法定节假日判断
    # 这里简化处理，仅判断周末
    
    return True

def get_last_trading_day(date: Optional[datetime] = None) -> datetime:
    """
    获取最近一个交易日
    如果今天是交易日，返回今天；否则返回上一个交易日
    """
    if date is None:
        date = datetime.now()
    
    # 如果今天是交易日，返回今天
    if is_trading_day(date):
        return date
    
    # 否则往回找，直到找到交易日
    current = date - timedelta(days=1)
    while not is_trading_day(current):
        current -= timedelta(days=1)
    
    return current

def get_last_n_trading_days(n: int, end_date: Optional[datetime] = None) -> List[datetime]:
    """
    获取最近N个交易日（包含今天如果是交易日）
    
    Args:
        n: 需要获取的交易日数量
        end_date: 结束日期，默认为今天
    
    Returns:
        list: 最近N个交易日的日期列表（datetime对象），按时间倒序
    """
    if end_date is None:
        end_date = datetime.now()
    
    trading_days = []
    current = end_date
    
    while len(trading_days) < n:
        if is_trading_day(current):
            trading_days.append(current)
        current -= timedelta(days=1)
    
    return trading_days

def format_trading_day_info(date: Optional[datetime] = None, include_time: bool = True) -> str:
    """
    格式化交易日信息字符串
    
    Args:
        date: 日期
        include_time: 是否包含时间
    
    Returns:
        str: 格式化后的字符串，如 "2024-01-15 14:30 (交易日)" 或 "2024-01-13 (最近交易日)"
    """
    if date is None:
        date = datetime.now()
    
    if is_trading_day(date):
        if include_time:
            return date.strftime("%Y-%m-%d %H:%M") + " (交易日)"
        else:
            return date.strftime("%Y-%m-%d") + " (交易日)"
    else:
        last_trading = get_last_trading_day(date)
        return last_trading.strftime("%Y-%m-%d") + " (最近交易日，今日非交易)"

if __name__ == "__main__":
    # 测试代码
    today = datetime.now()
    print(f"今天: {today.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"是否为交易日: {is_trading_day(today)}")
    print(f"最近交易日: {get_last_trading_day(today).strftime('%Y-%m-%d')}")
    print(f"最近7个交易日: {[d.strftime('%Y-%m-%d') for d in get_last_n_trading_days(7)]}")
    print(f"格式化信息: {format_trading_day_info(today)}")
