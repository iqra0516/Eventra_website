@echo off
cd /d "%~dp0"
echo Starting Eventra shared account server...
start "Eventra Server" cmd /k "python server.py || py server.py"
timeout /t 2 /nobreak >nul
start "" http://localhost:8080/index.html
echo.
echo IMPORTANT: Use this same address in every browser:
echo http://localhost:8080
echo Keep the Eventra Server window open while using the website.
pause
