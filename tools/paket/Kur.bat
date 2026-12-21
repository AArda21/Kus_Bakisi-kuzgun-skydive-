@echo off
cd /d "%~dp0"
echo === Kus Bakisi kurulum ===
python --version >nul 2>&1
if errorlevel 1 (
  echo Python bulunamadi. python.org adresinden 3.11 veya ustunu kur;
  echo kurarken "Add python.exe to PATH" kutusunu isaretle. Sonra Kur.bat i tekrar calistir.
  pause
  exit /b 1
)
python -m pip install --force-reinstall --no-cache-dir httpx httpcore h11 anyio idna certifi sniffio
python -m pip install -e ".[windows,audio]"
if errorlevel 1 (
  echo Kurulum hata verdi. Yukaridaki cikti sorunu gosterir.
  pause
  exit /b 1
)
if not exist .env copy .env.example .env >nul
echo.
python -c "import httpx; httpx.Client" 2>nul
if errorlevel 1 (
  echo httpx hala bozuk. Bu pencereyi bana yapistir.
  pause
  exit /b 1
)
echo Kurulum bitti. .env dosyasini Not Defteri ile acip kullanacagin anahtarlari yaz.
echo Sonra Kontrol.bat ile eksikleri gor, Baslat.bat ile uygulamayi ac.
notepad .env
pause
