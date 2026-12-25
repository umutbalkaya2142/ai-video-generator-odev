@echo off
setlocal
cd /d "%~dp0"
echo ===========================================
echo   AI Video Generator Baslatiliyor
echo ===========================================

:: Backend'i yeni bir pencerede baslat
echo Backend baslatiliyor...
start cmd /k "cd src\backend && venv\Scripts\activate && uvicorn app.main:app --env-file ../../.env --reload --port 8000"

:: Frontend'i yeni bir pencerede baslat
echo Frontend baslatiliyor...
start cmd /k "cd src\frontend && npm run dev"

echo.
echo Servisler yeni pencerelerde baslatildi.
echo Uygulamayi tarayicinizda acabilirsiniz.
echo ===========================================
pause
