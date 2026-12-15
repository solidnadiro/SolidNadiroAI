@echo off
rem SolidWorks acikken 3 canli senaryo: L braket, sac U profil + DXF, metin komutu
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
"%~dp0..\..\.venv\Scripts\python.exe" -W ignore tests\live_benchmarks.py
pause
