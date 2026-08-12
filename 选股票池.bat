@echo off
setlocal EnableExtensions
cd /d "%~dp0"
chcp 437 >nul

set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

where uv >nul 2>nul
if errorlevel 1 (
  echo [ERROR] uv not found.
  echo Install in PowerShell:
  echo   irm https://astral.sh/uv/install.ps1 ^| iex
  echo Press any key to exit.
  pause >nul
  exit /b 1
)

echo [1/2] uv sync --extra tdxquant ...
uv sync --extra tdxquant
if errorlevel 1 (
  echo [ERROR] uv sync failed.
  echo Press any key to exit.
  pause >nul
  exit /b 1
)

echo [2/2] select (latest write client; --dry-run local-only; --trade-date local-only) ...
uv run python scripts\run_select.py %*
set "ERR=%ERRORLEVEL%"
if not "%ERR%"=="0" (
  echo [ERROR] select failed, code %ERR%.
  echo Press any key to exit.
  pause >nul
  exit /b %ERR%
)

echo [OK] done.
echo Press any key to exit.
pause >nul
endlocal
