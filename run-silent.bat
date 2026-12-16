@echo off
cd /d "%~dp0"

rem 端口已在监听则直接退出，避免重复启动导致端口冲突
netstat -ano | findstr ":8787" | findstr LISTENING >nul 2>&1
if not errorlevel 1 exit /b 0

rem 不加 --log：完整请求/响应日志会无限增长（曾涨到 4.6GB 占满磁盘）
python converter.py --api-key 123 > stdout.log 2>&1
