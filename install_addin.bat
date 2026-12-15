@echo off
chcp 65001 >nul
setlocal
title SolidNadiro AI - Eklenti Kurulumu
set "ROOT=%~dp0"
set "SRC=%ROOT%addin\NadiroForge.AddIn"
set "DIST=%ROOT%addin\dist"
set "REGASM=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\RegAsm.exe"

:: Yonetici kontrolu (RegAsm HKLM'e yazar)
net session >nul 2>&1
if errorlevel 1 (
  echo Yonetici izni isteniyor...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

tasklist /FI "IMAGENAME eq SLDWORKS.exe" | find /I "SLDWORKS.exe" >nul && (
  echo [!] SolidWorks acik. Kurulumdan once kapatin, sonra bir tusa basin.
  pause
)

echo [1/3] Eklenti derleniyor...
pushd "%SRC%"
dotnet build -c Release -nologo -v q || (popd & echo [X] Derleme basarisiz & pause & exit /b 1)
popd

echo [2/3] Dosyalar kopyalaniyor: %DIST%
if not exist "%DIST%" mkdir "%DIST%"
xcopy /Y /E /Q "%SRC%\bin\Release\net48\*" "%DIST%\" >nul

echo [3/3] COM kaydi (RegAsm /codebase)...
"%REGASM%" /codebase "%DIST%\NadiroForge.AddIn.dll" /nologo || (echo [X] RegAsm basarisiz & pause & exit /b 1)

echo.
echo [OK] SolidNadiro AI eklentisi kuruldu.
echo      SolidWorks'u acin: sag paneldeki turuncu kup sekmesi. Gorunmezse Araclar ^> Eklentiler ^> SolidNadiro AI.
pause
