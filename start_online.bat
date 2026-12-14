@echo off
rem Starts the server and exposes it through a Cloudflare quick tunnel.
cd /d "%~dp0"

if not exist "%USERPROFILE%\tools\cloudflared.exe" (
  echo cloudflared not found. Download cloudflared-windows-amd64.exe from
  echo https://github.com/cloudflare/cloudflared/releases and save it as %USERPROFILE%\tools\cloudflared.exe
  pause
  exit /b 1
)

echo Starting the CCTV Eye server in a minimized window...
start "CCTV Eye server" /min .venv\Scripts\python.exe -m uvicorn app:app --port 8000

echo.
echo  Look for the https://....trycloudflare.com address below (it can take a minute to go live).
echo  To stop: close this window and the minimized "CCTV Eye server" window.
echo.

:link
"%USERPROFILE%\tools\cloudflared.exe" tunnel --no-autoupdate --url http://localhost:8000
echo.
echo  Tunnel stopped. Retrying in 20 seconds...
timeout /t 20 /nobreak >nul
goto link
