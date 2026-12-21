@echo off
cd /d "%~dp0"
python Model-Indir.py
if errorlevel 1 (
  echo Indirme basarisiz. Interneti kontrol et ve tekrar dene.
)
pause
