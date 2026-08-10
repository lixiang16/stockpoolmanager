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

echo [2/2] open write GUI ...
uv run python scripts\run_write.py
endlocal
