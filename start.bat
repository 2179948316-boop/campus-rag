@echo off
chcp 65001 >nul 2>&1
title RAG 知识库 - 一键启动

echo.
echo  ╔══════════════════════════════════════════╗
echo  ║   RAG 企业知识库问答系统 - 一键启动     ║
echo  ╚══════════════════════════════════════════╝
echo.

set PROJECT_ROOT=%~dp0

:: ---- 1. 检查 Ollama ----
echo [1/5] 检查 Ollama...
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo       [WARN] Ollama 未运行，尝试启动...
    start "" "C:\Users\%USERNAME%\AppData\Local\Programs\Ollama\ollama app.exe" >nul 2>&1
    timeout /t 3 /nobreak >nul
    curl -s http://localhost:11434/api/tags >nul 2>&1
    if errorlevel 1 (
        echo       [WARN] Ollama 启动失败，请手动启动后重试
    ) else (
        echo       [OK] Ollama 已启动
    )
) else (
    echo       [OK] Ollama 已运行
)

:: ---- 2. 检查 Ollama 模型 ----
echo [2/5] 检查 Ollama 模型...
E:\python\python.exe -c "import httpx; r=httpx.get('http://localhost:11434/api/tags',timeout=5); models=[m['name'] for m in r.json().get('models',[])]; missing=[m for m in ['deepseek-r1:1.5b','nomic-embed-text'] if not any(m in n for n in models)]; print(f'      缺少模型: {missing}' if missing else '      [OK] 模型已就绪')" 2>nul

:: ---- 3. 检查 MySQL ----
echo [3/5] 检查 MySQL...
E:\python\python.exe -c "import pymysql; pymysql.connect(host='localhost',port=3306,user='root',password='123456',database='rag_knowledge_base'); print('      [OK] MySQL 已连接')" 2>nul
if errorlevel 1 (
    echo       [WARN] MySQL 未连接，请确保:
    echo              - MySQL 服务已启动
    echo              - 已执行 init.sql 创建数据库
)

:: ---- 4. 启动后端 ----
echo [4/5] 启动后端服务...
start "RAG-Backend" cmd /k "cd /d "%PROJECT_ROOT%" && start_backend.bat"
echo       [OK] 后端窗口已打开 (端口 8000)

:: ---- 5. 启动前端 ----
echo [5/5] 启动前端服务...
start "RAG-Frontend" cmd /k "cd /d "%PROJECT_ROOT%" && start_frontend.bat"
echo       [OK] 前端窗口已打开 (端口 5173)

:: ---- 等待服务就绪 ----
echo.
echo 等待后端启动...
timeout /t 5 /nobreak >nul

:: ---- 打开浏览器 ----
echo.
echo 正在打开浏览器...
start "" http://localhost:5173

echo.
echo  ╔══════════════════════════════════════════╗
echo  ║          所有服务已启动!                 ║
echo  ║                                          ║
echo  ║  前端: http://localhost:5173             ║
echo  ║  后端: http://localhost:8000             ║
echo  ║  API文档: http://localhost:8000/docs     ║
echo  ║                                          ║
echo  ║  关闭方法: 关闭对应的命令行窗口          ║
echo  ╚══════════════════════════════════════════╝
echo.
pause
