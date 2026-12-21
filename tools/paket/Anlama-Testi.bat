@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -m kus_bakisi --anlama-testi
pause
