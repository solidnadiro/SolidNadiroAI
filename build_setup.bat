@echo off
chcp 65001 >nul
setlocal
title SolidNadiro AI - Kurulum dosyasi derleme
cd /d "%~dp0"
:: Tek kurulum dosyasi: installer\Output\SolidNadiro_Kurulum_<surum>.exe
:: Gerekenler: .venv (backend), dotnet SDK (eklenti), tools\innosetup\ISCC.exe (Inno Setup 6, tasinabilir)
set "ISCC=%~dp0tools\innosetup\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo [X] Inno Setup 6 bulunamadi: tools\innosetup\ISCC.exe & pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" (echo [X] .venv yok & pause & exit /b 1)
if not exist "models\onnx\all-MiniLM-L6-v2\onnx\model.onnx" (echo [X] models\onnx\all-MiniLM-L6-v2 yok ^(RAG gomme modeli^) & pause & exit /b 1)

echo [1/5] Birim testleri...
pushd backend
"..\.venv\Scripts\python.exe" -m pytest tests -q -p no:logging || (popd & echo [X] Testler basarisiz & pause & exit /b 1)
popd

echo       API ornekleri ^(rag\own_examples.json^)...
".venv\Scripts\python.exe" rag\build_index.py --examples-only || (echo [X] Ornekler uretilemedi & pause & exit /b 1)

echo [2/5] Backend exe ^(PyInstaller, PyTorch'suz^)...
".venv\Scripts\python.exe" -m PyInstaller nadiroforge.spec --noconfirm --clean --log-level WARN --distpath build\setup\dist --workpath build\setup\work || (echo [X] Derleme basarisiz & pause & exit /b 1)

echo       Ucuncu taraf lisanslari ^(THIRD_PARTY_LICENSES.txt^)...
".venv\Scripts\python.exe" scripts\third_party_licenses.py build\setup\work\nadiroforge || (echo [X] Lisans listesi uretilemedi & pause & exit /b 1)

echo [3/5] Duman testi...
:: Duman testi verisi (API dizini, log) paket klasorune yazilmasin
set "NADIROFORGE_HOME=%TEMP%\solidnadiro_duman"
start "" /B "build\setup\dist\NadiroForge_Backend\NadiroForge_Backend.exe" --port 8799
set "NADIROFORGE_HOME="
powershell -NoProfile -Command "for($i=0;$i -lt 90;$i++){try{$r=Invoke-RestMethod http://127.0.0.1:8799/api/health -TimeoutSec 2; if($r.ok){$c=Invoke-RestMethod http://127.0.0.1:8799/api/cards/catalog -TimeoutSec 10; Write-Host ('[OK] exe yanit veriyor, ' + $c.cards.Count + ' arac'); exit 0}}catch{}; Start-Sleep 1}; exit 1"
set ERR=%ERRORLEVEL%
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8799 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
if %ERR% NEQ 0 (echo [X] exe saglik kontrolu basarisiz & pause & exit /b 1)

echo [4/5] SolidWorks eklentisi ^(Release^)...
pushd addin\NadiroForge.AddIn
dotnet build -c Release -nologo -v q || (popd & echo [X] Eklenti derlenemedi & pause & exit /b 1)
popd

echo [5/5] Kurulum dosyasi ^(Inno Setup^)...
"%ISCC%" /Q installer\SolidNadiro.iss || (echo [X] Kurulum dosyasi derlenemedi & pause & exit /b 1)

echo.
for %%F in (installer\Output\SolidNadiro_Kurulum_*.exe) do echo [OK] %%F  ^(%%~zF bayt^)
:: Windows Defender ile tarama (varsa; sonuc bilgi amacli)
set "MPCMD=%ProgramFiles%\Windows Defender\MpCmdRun.exe"
if exist "%MPCMD%" (
  for %%F in (installer\Output\SolidNadiro_Kurulum_*.exe) do "%MPCMD%" -Scan -ScanType 3 -File "%~dp0%%F" -DisableRemediation
  "%MPCMD%" -Scan -ScanType 3 -File "%~dp0build\setup\dist\NadiroForge_Backend" -DisableRemediation
)
echo      Kurulum yonetici onayi ister ^(eklenti kaydi^); SolidWorks kapaliyken calistirin.
pause
