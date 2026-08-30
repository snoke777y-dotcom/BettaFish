@echo off
setlocal EnableExtensions
REM Cross-platform bootstrap (Windows).
REM Switch the console code page to UTF-8 so LightRAG splash emojis (e.g. U+1F4E1)
REM can be printed. This does NOT enable Python UTF-8 mode / change app encoding.
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PYTHONUNBUFFERED=1"
REM Unset UTF-8 mode if a parent shell exported it.
set "PYTHONUTF8="

cd /d "%~dp0..\.."
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "%~dp0start.py" %*
) else (
  python "%~dp0start.py" %*
)
exit /b %ERRORLEVEL%
