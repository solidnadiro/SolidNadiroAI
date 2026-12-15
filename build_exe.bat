@echo off
chcp 65001 >nul
setlocal
title NadiroForge AI - EXE Derleme
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo .venv yok, once start_nadiroforge.bat calistirin & pause & exit /b 1)

echo [1/3] Birim testleri...
".venv\Scripts\python.exe" -m pytest backend\tests -q || (echo [X] Testler basarisiz & pause & exit /b 1)

echo [2/3] PyInstaller (onedir)...
".venv\Scripts\python.exe" -m PyInstaller nadiroforge.spec --noconfirm --clean || (echo [X] Derleme basarisiz & pause & exit /b 1)

echo [3/3] Duman testi...
start "" /B "dist\NadiroForge_Backend\NadiroForge_Backend.exe" --port 8799
powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){try{$r=Invoke-RestMethod http://127.0.0.1:8799/api/health -TimeoutSec 2; if($r.ok){Write-Host '[OK] exe yanit veriyor' ; exit 0}}catch{}; Start-Sleep 1}; exit 1"
set ERR=%ERRORLEVEL%
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8799 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
if %ERR% NEQ 0 (echo [X] exe saglik kontrolu basarisiz & pause & exit /b 1)

echo.
echo [OK] dist\NadiroForge_Backend\NadiroForge_Backend.exe hazir.
echo      start_nadiroforge.bat exe varsa otomatik onu kullanir.
pause
