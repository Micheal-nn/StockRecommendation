#!/bin/bash

# 启动脚本 - Linux/Mac

echo "智能股票推荐系统启动器"
echo "====================="

while true; do
    echo ""
    echo "请选择运行模式:"
    echo "1. 初始化系统"
    echo "2. 启动Web界面"
    echo "3. 启动API服务器"
    echo "4. 生成推荐"
    echo "5. 测试数据采集"
    echo "6. 退出"
    echo ""
    read -p "请输入选项 (1-6): " choice
    
    case $choice in
        1)
            echo ""
            echo "正在初始化系统..."
            python3 main.py init
            ;;
        2)
            echo ""
            echo "正在启动Web界面..."
            echo "浏览器将自动打开 http://localhost:8501"
            python3 main.py web
            ;;
        3)
            echo ""
            echo "正在启动API服务器..."
            echo "API文档地址: http://localhost:8000/docs"
            python3 main.py api
            ;;
        4)
            echo ""
            echo "正在生成推荐..."
            python3 main.py recommend
            ;;
        5)
            echo ""
            echo "正在测试数据采集..."
            python3 tests/test_data.py
            ;;
        6)
            echo ""
            echo "再见！"
            exit 0
            ;;
        *)
            echo "无效选项，请重新选择"
            ;;
    esac
    
    echo ""
    read -p "按回车键继续..." dummy
done