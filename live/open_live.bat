@echo off
rem Serves live_btc.html on http://127.0.0.1:8765 and opens it in your default browser.
rem (You can also just double-click live_btc.html; this is the fallback if a browser blocks file:// pages.)
cd /d "%~dp0"
start "" http://127.0.0.1:8765/live_btc.html
"%~dp0..\.venv\Scripts\python.exe" -m http.server 8765 --bind 127.0.0.1
