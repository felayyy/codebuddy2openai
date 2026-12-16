@echo off
cd /d "%~dp0"
start "codebuddy2openai" /min python converter.py --api-key 123
echo Started: http://127.0.0.1:8787/v1   API Key: 123
echo Close the minimized window to stop the service.
timeout /t 3 >nul
