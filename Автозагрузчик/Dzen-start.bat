@echo off
setlocal
chcp 65001 >nul
set "PY=%LOCALAPPDATA%\DzenDraftLoader\venv\Scripts\python.exe"
set "DEST=%LOCALAPPDATA%\DzenDraftLoader\versions\6b9eed2e5d1ace23f66f218e68916b25b992a70e"
set "STAGE=%DEST%.%RANDOM%-%RANDOM%"
if not exist "%PY%" goto fail
if exist "%DEST%\Автозагрузчик\main.py" goto run
mkdir "%STAGE%" || goto fail
git -C "%STAGE%" init -q || goto fail
git -C "%STAGE%" fetch --no-tags --depth=1 https://github.com/Ivan-Galkin/dzen_new.git 6b9eed2e5d1ace23f66f218e68916b25b992a70e || goto fail
git -C "%STAGE%" checkout FETCH_HEAD -- "Автозагрузчик" || goto fail
move "%STAGE%" "%DEST%" >nul || goto fail
:run
cd /d "%DEST%\Автозагрузчик" || goto fail
set PYTHONUTF8=1
echo Version 6b9eed2e
"%PY%" main.py run
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
:fail
echo Setup failed. See the message above.
pause
exit /b 1
