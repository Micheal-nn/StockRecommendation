# 📈 智能股票推荐系统

基于 AKShare 的智能股票和 ETF 推荐系统，支持多策略分析、自动推送和可视化展示。

## ✨ 功能特点

- 📊 **多源数据采集**: 基于 AKShare 获取实时股票和 ETF 数据
- 🤖 **智能选股策略**: 支持价值投资、成长投资、技术分析、资金流向等多种策略
- 📈 **ETF 精选推荐**: 宽基趋势、行业景气、低波防守三种 ETF 策略
- 🖥️ **美观 Web 界面**: Streamlit 构建的直观可视化界面
- 📱 **每日推送通知**: 支持邮件和微信推送，及时获取推荐
- 📝 **智能推荐理由**: 自动生成详细的推荐分析和风险提示
- ⏰ **自动化运行**: 每日自动更新数据和生成推荐
- 🔄 **历史数据追踪**: 查看 7 天历史推荐记录和表现

## 🛠️ 技术栈

- **数据源**: AKShare (主要)、AData (备用)
- **后端框架**: FastAPI
- **前端框架**: Streamlit
- **数据库**: SQLite (可扩展至 MySQL/PostgreSQL)
- **ORM**: SQLAlchemy
- **任务调度**: APScheduler
- **HTTP 服务器**: Uvicorn

## 📁 项目结构

```
StockRecommendation/
├── src/
│   ├── api/              # FastAPI 接口
│   │   ├── main.py      # 主 API 应用
│   │   ├── historical.py # 历史推荐路由
│   │   └── historical_init.py
│   ├── analysis/         # 分析模块
│   │   ├── engine.py    # 推荐引擎
│   │   └── strategies.py # 策略定义
│   ├── config/          # 配置管理
│   │   └── settings.py # 全局配置
│   ├── data/            # 数据层
│   │   ├── database.py  # 数据库操作
│   │   ├── models.py    # 数据模型
│   │   └── collector.py # 数据采集器
│   ├── ui/              # 用户界面
│   │   ├── streamlit_app.py # 主界面
│   │   └── historical_app.py
│   └── utils/           # 工具函数
│       ├── scheduler.py      # 任务调度
│       ├── notification.py  # 推送通知
│       ├── trading_calendar.py # 交易日历
│       └── system_scheduler.py # 系统初始化
├── tests/                # 测试文件
├── data/                 # 数据存储
├── logs/                 # 日志文件
├── main.py              # 主程序入口
├── start_api.py         # API 启动脚本
├── start_web.py         # Web 启动脚本
├── requirements.txt      # 依赖包
├── .env.example        # 环境变量示例
├── REQUIREMENTS.md      # 详细需求文档
└── README.md           # 项目说明
```

## 🚀 快速开始

### 1. 环境准备

**系统要求:**
- Python >= 3.8
- pip 包管理器
- 网络连接（用于数据采集）

**安装依赖:**
```bash
pip install -r requirements.txt
```

### 2. 配置环境

创建并编辑 `.env` 文件:
```bash
cp .env.example .env
```

编辑 `.env` 文件配置以下内容:

```bash
# 数据库配置
DATABASE_URL=sqlite:///./data/stock_recommendation.db

# API 配置
API_HOST=0.0.0.0
API_PORT=8000

# 邮件配置（用于推送通知）
EMAIL_SMTP_SERVER=smtp.qq.com
EMAIL_SMTP_PORT=587
EMAIL_USERNAME=your_email@qq.com
EMAIL_PASSWORD=your_password
EMAIL_TO=recipient@example.com

# 日志配置
LOG_LEVEL=INFO

# 调度配置
SCHEDULER_ENABLED=true
DAILY_PUSH_TIME=09:00

# 风控配置
MAX_POSITION_SIZE=0.1
MAX_SECTORS=5
MIN_LIQUIDITY=1000000
```

### 3. 系统初始化

**首次运行前初始化数据库:**
```bash
# 方式 1: 启动 API 时自动初始化
python start_api.py

# 方式 2: 直接调用
python -c "from src.data.database import init_database; init_database()"
```

### 4. 启动服务

**启动 API 服务器（终端 1）:**
```bash
# 使用启动脚本（推荐）
python start_api.py
```

**启动 Web 界面（终端 2）:**
```bash
# 使用启动脚本（推荐）
python start_web.py
```

### 5. 访问系统

- **Web 界面**: http://localhost:8501
- **API 文档**: http://localhost:8000/docs
- **API 服务**: http://localhost:8000

## 📊 推荐策略说明

### 股票推荐策略（4 种）

#### 1. 价值投资策略
- **核心理念**: 低估值 + 盈利稳
- **筛选条件**: PE 低于行业均值、股息率 > 2%、近 3 季度盈利增长

#### 2. 成长投资策略
- **核心理念**: 高成长 + 高景气
- **筛选条件**: 营收和利润增长 > 行业均值、ROE > 10%

#### 3. 技术分析策略
- **核心理念**: 强者恒强，趋势为王
- **筛选条件**: 均线多头排列、成交量增长、10 日涨幅前 20%

#### 4. 资金流向策略
- **核心理念**: 资金为王，跟随主力
- **筛选条件**: 主力资金净流入、换手率适中

### ETF 推荐策略（3 种）

#### 1. 宽基趋势策略
- 沪深 300、中证 500、创业板指中优选
- 10 日涨幅为正、站上 20 日均线

#### 2. 行业景气策略
- 高景气行业 ETF
- 行业 3 日涨幅 > 市场均值、资金净流入

#### 3. 低波防守策略
- 低波、黄金、短债 ETF
- 20 日波动率 < 15%

## ⚙️ 自动化功能

### 每日自动任务

- **数据更新**: 每天 18:00
- **推荐生成**: 每天 00:10
- **推送通知**: 每天 09:00

### 启动初始化

- 自动初始化数据库
- 生成 7 天历史推荐数据
- 检查并补充今日推荐

## 🔧 常见问题

### 1. ModuleNotFoundError: no module named src

**解决方案**:
```bash
# 确认在项目根目录
cd D:\models\myproject\StockRecommendation
python start_api.py
```

### 2. 端口被占用

**解决方案**:
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <进程ID>
```

## 📞 技术支持

- 查看 [REQUIREMENTS.md](REQUIREMENTS.md) 了解详细需求
- 查看日志文件 `logs/stock_recommendation.log`
- 运行测试脚本排查问题

## ⚠️ 免责声明

本系统仅供学习和研究使用，不构成投资建议。投资有风险，入市需谨慎。

---

**🎊 智能股票推荐系统 - 让投资更简单！**