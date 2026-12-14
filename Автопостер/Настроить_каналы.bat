@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "ROOT=%LOCALAPPDATA%\DzenDraftLoader"
set "PY=%ROOT%\venv\Scripts\python.exe"
set "CACHE=%ROOT%\poster-source"
if not exist "%PY%" goto fail
if not exist "%CACHE%\.git" git init -q "%CACHE%" || goto fail
git -C "%CACHE%" fetch --no-auto-maintenance --no-tags --depth=1 https://github.com/Ivan-Galkin/dzen_new.git refs/heads/master || goto fail
git -C "%CACHE%" checkout -q FETCH_HEAD -- "Автозагрузчик/parser.py" "Автопостер" "Рассказы" || goto fail
cd /d "%CACHE%\Автопостер" || goto fail
"%PY%" -c "import PIL, win32crypt" 2>nul || "%PY%" -m pip install pillow pywin32 || goto fail
"%PY%" -u poster.py configure
pause
exit /b
:fail
echo Ошибка установки. Проверьте Git и окружение автозагрузчика.
pause
exit /b 1
