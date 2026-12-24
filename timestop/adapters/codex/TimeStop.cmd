@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
where py >nul 2>nul
if errorlevel 1 (
  python -B -E -s -X utf8 scripts\setup_codex.py
) else (
  py -3 -B -E -s -X utf8 scripts\setup_codex.py
)
set "code=%errorlevel%"
popd
pause
exit /b %code%
