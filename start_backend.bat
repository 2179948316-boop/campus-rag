@echo off
chcp 65001 >nul 2>&1
title RAG 知识库 - 后端服务

echo ============================================
echo   RAG 企业知识库 - 后端启动脚本
echo ============================================
echo.

:: ---- 配置 ----
set PYTHON=E:\python\python.exe
set PROJECT_ROOT=%~dp0
set BACKEND_DIR=%PROJECT_ROOT%backend
set DATA_DIR=%PROJECT_ROOT%data

:: ---- 检查 Python ----
if not exist "%PYTHON%" (
    echo [ERROR] 未找到 Python: %PYTHON%
    echo         请修改脚本中的 PYTHON 变量指向正确的 Python 路径
    pause
    exit /b 1
)
echo [OK] Python: %PYTHON%

:: ---- 检查 .env ----
if not exist "%BACKEND_DIR%\.env" (
    echo [WARN] 未找到 backend\.env，从 .env.example 复制...
    if exist "%BACKEND_DIR%\.env.example" (
        copy "%BACKEND_DIR%\.env.example" "%BACKEND_DIR%\.env" >nul
        echo [OK] 已创建 backend\.env，请根据实际环境修改配置
    ) else (
        echo [ERROR] backend\.env.example 也不存在
        pause
        exit /b 1
    )
)

:: ---- 创建数据目录 ----
if not exist "%DATA_DIR%\chroma_db" mkdir "%DATA_DIR%\chroma_db"
if not exist "%DATA_DIR%\uploads" mkdir "%DATA_DIR%\uploads"
echo [OK] 数据目录: %DATA_DIR%

:: ---- 检查依赖 ----
echo.
echo 检查 Python 依赖...
"%PYTHON%" -c "import fastapi; import uvicorn; import sqlalchemy; import chromadb" >nul 2>&1
if errorlevel 1 (
    echo [INFO] 缺少依赖，正在安装...
    "%PYTHON%" -m pip install -r "%BACKEND_DIR%\requirements.txt" --quiet
    if errorlevel 1 (
        echo [ERROR] 依赖安装失败，请检查网络连接或手动安装
        pause
        exit /b 1
    )
    echo [OK] 依赖安装完成
) else (
    echo [OK] 依赖已就绪
)

:: ---- 检查 Ollama ----
echo.
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo [WARN] Ollama 未运行 (http://localhost:11434)
    echo        请先启动 Ollama 并拉取模型:
    echo          ollama pull deepseek-r1:1.5b
    echo          ollama pull nomic-embed-text
) else (
    echo [OK] Ollama 已运行
)

:: ---- 检查 MySQL ----
"%PYTHON%" -c "import pymysql; conn=pymysql.connect(host='localhost',port=3306,user='root',password='123456',database='rag_knowledge_base'); conn.close(); print('[OK] MySQL 已连接')" 2>nul
if errorlevel 1 (
    echo [WARN] MySQL 未连接或数据库未创建
    echo        请确保 MySQL 运行中并执行 init.sql 初始化数据库
)

:: ---- 启动服务 ----
echo.
echo ============================================
echo   启动后端服务 (端口 8000)
echo   访问地址: http://localhost:8000
echo   API 文档: http://localhost:8000/docs
echo   健康检查: http://localhost:8000/api/health
echo ============================================
echo.

cd /d "%BACKEND_DIR%"
"%PYTHON%" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
