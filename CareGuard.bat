@echo off
setlocal enabledelayedexpansion
title CareGuard — Starting Up

:: ── Config ──────────────────────────────────────────────────────
set PROJECT=%~dp0
set CONDA_ENV=cgenv
set BACKEND_PORT=8000
set FRONTEND_PORT=3000

:: Auto-detect conda root (miniconda3 or anaconda3)
set CONDA_ROOT=
if exist "%USERPROFILE%\miniconda3\Scripts\activate.bat"  set CONDA_ROOT=%USERPROFILE%\miniconda3
if exist "%USERPROFILE%\anaconda3\Scripts\activate.bat"   set CONDA_ROOT=%USERPROFILE%\anaconda3
if "%CONDA_ROOT%"=="" (
    echo  ERROR: Could not find Miniconda or Anaconda.
    echo  Set CONDA_ROOT manually at the top of this file.
    pause & exit /b 1
)
set ACTIVATE=%CONDA_ROOT%\Scripts\activate.bat

:: ── Header ──────────────────────────────────────────────────────
cls
echo.
echo  +===========================================+
echo  ^|        CareGuard  ^|  Readmission AI        ^|
echo  +===========================================+
echo.

:: ── Already running? ────────────────────────────────────────────
curl -s -o NUL -m 2 http://127.0.0.1:%BACKEND_PORT%/health >NUL 2>&1
if %errorlevel% equ 0 (
    echo  Already running — opening browser.
    start "" http://localhost:%FRONTEND_PORT%
    timeout /t 2 /nobreak >NUL
    exit /b 0
)

:: ── 1. Ollama ────────────────────────────────────────────────────
echo  [1/3]  Ollama ...
tasklist /fi "IMAGENAME eq ollama.exe" 2>NUL | find /I "ollama.exe" >NUL 2>&1
if %errorlevel% neq 0 (
    where ollama >NUL 2>&1
    if %errorlevel% equ 0 (
        start "CareGuard - Ollama" /min ollama serve
        timeout /t 3 /nobreak >NUL
        echo          started
    ) else (
        echo          not installed — care plans will use fallback text
    )
) else (
    echo          already running
)

:: ── 2. Backend ──────────────────────────────────────────────────
echo  [2/3]  Backend ...
set BACKEND_CMD=title CareGuard Backend ^& ^
    call "%ACTIVATE%" %CONDA_ENV% ^& ^
    cd /d "%PROJECT%" ^& ^
    uvicorn backend.main:app --host 127.0.0.1 --port %BACKEND_PORT%

start "CareGuard - Backend" /min cmd /k "%BACKEND_CMD%"

:: Poll until the health endpoint answers (max 60 s)
set /a tries=0
:wait_backend
set /a tries+=1
if !tries! gtr 30 (
    echo          WARNING: backend taking longer than expected.
    echo          Check the "CareGuard - Backend" taskbar window for errors.
    goto frontend
)
timeout /t 2 /nobreak >NUL
curl -s -o NUL -m 2 http://127.0.0.1:%BACKEND_PORT%/health >NUL 2>&1
if %errorlevel% neq 0 goto wait_backend
echo          ready on port %BACKEND_PORT%

:: ── 3. Frontend ─────────────────────────────────────────────────
:frontend
echo  [3/3]  Frontend ...
start "CareGuard - Frontend" /min cmd /k "title CareGuard Frontend & cd /d %PROJECT%frontend & npm run dev"

:: Wait for Vite (it starts fast, 5 s is plenty)
timeout /t 5 /nobreak >NUL
echo          ready on port %FRONTEND_PORT%

:: ── Open browser ────────────────────────────────────────────────
echo.
echo  Opening http://localhost:%FRONTEND_PORT% ...
start "" http://localhost:%FRONTEND_PORT%

echo.
echo  +===========================================+
echo  ^|  CareGuard is running                     ^|
echo  ^|  http://localhost:%FRONTEND_PORT%                      ^|
echo  ^|                                           ^|
echo  ^|  Minimise this window to keep it alive.   ^|
echo  ^|  Close it (and Backend/Frontend windows)  ^|
echo  ^|  to shut everything down.                 ^|
echo  +===========================================+
echo.
pause
