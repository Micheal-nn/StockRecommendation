"""
启动脚本 - Windows批处理文件
"""

@echo off
echo 智能股票推荐系统启动器
echo =====================

:menu
echo.
echo 请选择运行模式:
echo 1. 初始化系统
echo 2. 启动Web界面
echo 3. 启动API服务器
echo 4. 生成推荐
echo 5. 测试数据采集
echo 6. 退出
echo.
set /p choice=请输入选项 (1-6): 

if "%choice%"=="1" goto init
if "%choice%"=="2" goto web
if "%choice%"=="3" goto api
if "%choice%"=="4" goto recommend
if "%choice%"=="5" goto test
if "%choice%"=="6" goto exit
echo 无效选项，请重新选择
goto menu

:init
echo.
echo 正在初始化系统...
python main.py init
pause
goto menu

:web
echo.
echo 正在启动Web界面...
echo 浏览器将自动打开 http://localhost:8501
python main.py web
pause
goto menu

:api
echo.
echo 正在启动API服务器...
echo API文档地址: http://localhost:8000/docs
python main.py api
pause
goto menu

:recommend
echo.
echo 正在生成推荐...
python main.py recommend
pause
goto menu

:test
echo.
echo 正在测试数据采集...
python tests/test_data.py
pause
goto menu

:exit
echo.
echo 再见！
exit