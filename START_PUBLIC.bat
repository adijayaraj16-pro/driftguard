@echo off
rem Public link for judges: starts the dashboard and a Cloudflare quick tunnel to it.
rem The laptop must stay on and online. The https://....trycloudflare.com link appears in logs\tunnel.log
cd /d %~dp0
if not exist bin\cloudflared.exe (
  echo Downloading cloudflared from Cloudflare's GitHub releases...
  mkdir bin 2>nul
  curl -L -o bin\cloudflared.exe https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe
)
mkdir logs 2>nul
start "DriftGuard dashboard" /min cmd /c "cd dashboard && ..\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501 --server.headless true"
start "DriftGuard public link" /min cmd /c "bin\cloudflared.exe tunnel --no-autoupdate --url http://localhost:8501 > logs\tunnel.log 2>&1"
timeout /t 15 >nul
findstr /r "https://.*trycloudflare.com" logs\tunnel.log
echo Open the link above on any device. Keep this laptop on.
pause
