@echo off
setlocal

cd /d "%~dp0"

tasklist /fi "imagename eq start_server.exe" | find /i "start_server.exe" >nul
if errorlevel 1 (
    start "" "%~dp0start_server.exe"
    timeout /t 2 /nobreak >nul
)

tasklist /fi "imagename eq start_client.exe" | find /i "start_client.exe" >nul
if errorlevel 1 (
    start "" "%~dp0start_client.exe"
)

endlocal
