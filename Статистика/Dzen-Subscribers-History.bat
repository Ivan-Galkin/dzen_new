@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "ROOT=%LOCALAPPDATA%\DzenDraftLoader"
set "PY=%ROOT%\venv\Scripts\python.exe"
set "CACHE=%ROOT%\stats-source"
if not exist "%PY%" goto fail
if not exist "%CACHE%\.git" (
  git init -q "%CACHE%" || goto fail
)
git -C "%CACHE%" fetch --no-auto-maintenance --no-tags --depth=1 https://github.com/Ivan-Galkin/dzen_new.git refs/heads/master || goto fail
git -C "%CACHE%" checkout FETCH_HEAD -- "Статистика/export_stats.py" || goto fail
"%PY%" "%CACHE%\Статистика\export_stats.py" --history
set "RESULT=%ERRORLEVEL%"
echo %ROOT%\stats-history.txt
pause
exit /b %RESULT%
:fail
echo Update failed. Check GitHub access and DzenDraftLoader installation.
pause
exit /b 1
