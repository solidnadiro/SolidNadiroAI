@echo off
chcp 65001 >nul
setlocal
title SolidNadiro AI Backend
cd /d "%~dp0"
set "LMS=%USERPROFILE%\.lmstudio\bin\lms.exe"
where lms >nul 2>&1 && set "LMS=lms"

echo ================================================
echo   SolidNadiro AI  -  lokal SolidWorks AI ajani
echo ================================================

:: 1) LM Studio sunucusu
powershell -NoProfile -Command "try{Invoke-WebRequest -UseBasicParsing http://127.0.0.1:1234/v1/models -TimeoutSec 2 | Out-Null; exit 0}catch{exit 1}"
if errorlevel 1 (
  echo [1/3] LM Studio sunucusu kapali, baslatiliyor...
  "%LMS%" server start
) else (
  echo [1/3] LM Studio sunucusu calisiyor ^(127.0.0.1:1234^)
)

:: 2) SolidWorks eklenti kaydi
set "GUID={6E1C7F3A-4B2D-4F8E-9A61-2D3C5B7A9F10}"
reg query "HKLM\SOFTWARE\SolidWorks\Addins\%GUID%" >nul 2>&1
if errorlevel 1 (
  echo [2/3] [!] SolidWorks Task Pane eklentisi KAYITLI DEGIL. install_addin.bat'i calistirin.
) else (
  echo [2/3] SolidWorks Task Pane eklentisi kayitli
)
tasklist /FI "IMAGENAME eq SLDWORKS.exe" | find /I "SLDWORKS.exe" >nul && (echo       SolidWorks acik) || (echo       SolidWorks kapali - modelleme icin acin)

:: 3) Backend (paketlenmis exe varsa onu, yoksa .venv)
if exist "%~dp0dist\NadiroForge_Backend\NadiroForge_Backend.exe" (
  echo [3/3] Backend ^(exe^) baslatiliyor: http://127.0.0.1:8765
  "%~dp0dist\NadiroForge_Backend\NadiroForge_Backend.exe"
  goto :end
)
if not exist ".venv\Scripts\python.exe" (
  echo [3/3] Sanal ortam yok, olusturuluyor ^(ilk kurulum birkac dakika surer^)...
  python -m venv .venv || (echo Python 3.11 gerekli & pause & exit /b 1)
  ".venv\Scripts\python.exe" -m pip install -q torch --index-url https://download.pytorch.org/whl/cpu
  ".venv\Scripts\python.exe" -m pip install -q -r backend\requirements.txt
)
call ".venv\Scripts\activate.bat"
echo [3/3] Backend baslatiliyor: http://127.0.0.1:8765  ^(kapatmak icin Ctrl+C^)
python backend\main.py

:end
pause
