@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
python -m kus_bakisi
if errorlevel 1 (
  echo.
  echo Bir hata oldu. Once Kur.bat calistirdin mi?
  pause
)
