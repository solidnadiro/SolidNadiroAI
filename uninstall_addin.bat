@echo off
chcp 65001 >nul
set "DLL=%~dp0addin\dist\NadiroForge.AddIn.dll"
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\RegAsm.exe" /unregister "%DLL%" /nologo
echo NadiroForge AI eklentisi kaldirildi.
pause
