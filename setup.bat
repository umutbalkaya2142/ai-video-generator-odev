@echo off
setlocal
cd /d "%~dp0"
echo ===========================================
echo   AI Video Generator Kurulum Baslatiliyor
echo ===========================================

:: FFmpeg kontrolü
where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
    echo.
    echo [UYARI] FFmpeg sisteminizde bulunamadi. 
    echo Video ve altyazi islemleri icin FFmpeg yuklemeniz onerilir.
    echo Yuklemek icin: winget install ffmpeg
    echo.
)

:: Backend kurulumu
echo [1/2] Backend bagimliliklari yukleniyor...
cd src\backend
if not exist venv (
    python -m venv venv || exit /b 1
)
call venv\Scripts\activate
python -m pip install -r requirements.txt || exit /b 1
cd ..\..

:: Frontend kurulumu
echo [2/2] Frontend bagimliliklari yukleniyor...
cd src\frontend
call npm ci || exit /b 1
cd ..\..

echo ===========================================
echo   Kurulum Tamamlandi!
echo   Calistirmak icin: start.bat
echo ===========================================
pause
