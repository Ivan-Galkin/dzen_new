@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "ROOT=%LOCALAPPDATA%\DzenDraftLoader"
set "PY=%ROOT%\venv\Scripts\python.exe"
set "CACHE=%ROOT%\loader-source"
if not exist "%PY%" goto fail
if not exist "%CACHE%\.git" git init -q "%CACHE%" || goto fail
git -C "%CACHE%" fetch --no-auto-maintenance --no-tags --depth=1 https://github.com/Ivan-Galkin/dzen_new.git refs/heads/master || goto fail
set "REV="
for /f %%i in ('git -C "%CACHE%" rev-parse FETCH_HEAD') do set "REV=%%i"
if not defined REV goto fail
git -C "%CACHE%" checkout "%REV%" -- "Автозагрузчик" || goto fail
cd /d "%CACHE%\Автозагрузчик" || goto fail
echo Version %REV%
"%PY%" main.py run
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
:fail
echo Update failed. See the message above.
pause
exit /b 1
