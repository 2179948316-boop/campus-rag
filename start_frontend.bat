@echo off
chcp 65001 >nul 2>&1
title RAG 知识库 - 前端服务

echo ============================================
echo   RAG 企业知识库 - 前端启动脚本
echo ============================================
echo.

:: ---- 配置 ----
set PROJECT_ROOT=%~dp0
set FRONTEND_DIR=%PROJECT_ROOT%frontend

:: ---- 检查 Node.js ----
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未找到 Node.js，请先安装 Node.js
    echo         下载地址: https://nodejs.org
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('node -v') do echo [OK] Node.js: %%v
for /f "tokens=*" %%v in ('npm -v') do echo [OK] npm: %%v

:: ---- 检查后端是否运行 ----
curl -s http://localhost:8000/api/health >nul 2>&1
if errorlevel 1 (
    echo.
    echo [WARN] 后端服务未运行 (http://localhost:8000)
    echo        前端启动后 API 请求将返回错误
    echo        建议先运行 start_backend.bat 启动后端
) else (
    echo [OK] 后端服务已运行
)

:: ---- 安装依赖 ----
if not exist "%FRONTEND_DIR%\node_modules" (
    echo.
    echo [INFO] 首次运行，安装前端依赖...
    cd /d "%FRONTEND_DIR%"
    call npm install
    if errorlevel 1 (
        echo [ERROR] 依赖安装失败，请检查网络连接
        pause
        exit /b 1
    )
    echo [OK] 依赖安装完成
) else (
    echo [OK] 前端依赖已就绪
)

:: ---- 启动服务 ----
echo.
echo ============================================
echo   启动前端开发服务器 (端口 5173)
echo   访问地址: http://localhost:5173
echo ============================================
echo.

cd /d "%FRONTEND_DIR%"
call npm run dev

pause
