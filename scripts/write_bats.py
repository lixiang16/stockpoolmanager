"""生成纯 ASCII 的 bat：只负责调 uv，中文提示全部在 Python/Tk 窗口。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GEN = r"""@echo off
setlocal EnableExtensions
cd /d "%~dp0"
REM Keep console English-only to avoid mojibake on Chinese Windows.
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

echo [1/2] uv sync ...
uv sync
if errorlevel 1 (
  echo [ERROR] uv sync failed.
  echo Press any key to exit.
  pause >nul
  exit /b 1
)

echo [2/2] generate ...
uv run python scripts\run_generate.py
set "ERR=%ERRORLEVEL%"
if not "%ERR%"=="0" (
  echo [ERROR] generate failed, code %ERR%.
  echo Press any key to exit.
  pause >nul
  exit /b %ERR%
)

echo [OK] done.
echo Press any key to exit.
pause >nul
endlocal
"""

GUI = r"""@echo off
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

uv sync
if errorlevel 1 (
  echo [ERROR] uv sync failed.
  echo Press any key to exit.
  pause >nul
  exit /b 1
)

uv run python scripts\run_gui.py
endlocal
"""

WRITE = r"""@echo off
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
"""

SELECT = r"""@echo off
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
"""

EXPORT_ALT = r"""@echo off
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

echo [1/2] uv sync ...
uv sync
if errorlevel 1 (
  echo [ERROR] uv sync failed.
  echo Press any key to exit.
  pause >nul
  exit /b 1
)

echo [2/2] export alt TDX blocks (txt + excel) ...
uv run python scripts\run_export_blocks.py
set "ERR=%ERRORLEVEL%"
if not "%ERR%"=="0" (
  echo [ERROR] export failed, code %ERR%.
  echo Press any key to exit.
  pause >nul
  exit /b %ERR%
)

echo [OK] done.
echo Press any key to exit.
pause >nul
endlocal
"""


def write_bat(path: Path, text: str) -> None:
    data = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")
    path.write_bytes(data)


def main() -> None:
    write_bat(ROOT / "生成票池.bat", GEN)
    write_bat(ROOT / "打开配置窗口.bat", GUI)
    write_bat(ROOT / "写入板块.bat", WRITE)
    write_bat(ROOT / "选股票池.bat", SELECT)
    write_bat(ROOT / "导出备用板块.bat", EXPORT_ALT)
    print("ok")


if __name__ == "__main__":
    main()
