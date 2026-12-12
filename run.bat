@echo off
cd /d "%~dp0"
where npm >nul 2>nul
if %errorlevel% neq 0 (
  echo Node.js e npm nao encontrados. Instale Node.js e execute npm install nesta pasta.
  pause
  exit /b 1
)
npm run build
if %errorlevel% neq 0 (
  pause
  exit /b 1
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 app.py
) else (
  where python >nul 2>nul
  if %errorlevel%==0 (
    python app.py
  ) else (
    echo Python 3 nao encontrado. Instale Python 3 para iniciar o Azure Sprint Planner.
    pause
    exit /b 1
  )
)
pause
