@echo off
REM AI Trading Swarm - Windows Launcher

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH!
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

REM Set Python path (adjust if needed)
set PYTHON=python

REM Check for virtual environment
if exist "venv\Scripts\python.exe" (
    set PYTHON=venv\Scripts\python.exe
    echo Using virtual environment
)

REM Parse command line arguments
if "%1"=="" goto gui
if "%1"=="--mode" goto mode
if "%1"=="--config" goto config
if "%1"=="--hardware-check" goto hardware
if "%1"=="--help" goto help
if "%1"=="-h" goto help

:gui
echo Starting AI Trading Swarm GUI...
%PYTHON% main.py
goto end

:mode
if "%2"=="" goto error
echo Starting in %2 mode...
%PYTHON% main.py --mode %2
goto end

:config
if "%2"=="" goto error
echo Running configuration %2...
%PYTHON% main.py --config %2
goto end

:hardware
echo Running hardware check...
%PYTHON% main.py --hardware-check
goto end

:help
echo AI Trading Swarm - Enhanced Edition
echo Usage:
echo   run.bat                    Start GUI mode
echo   run.bat --mode MODE        Start in specific mode (paper/live/backtest)
echo   run.bat --config ACTION    Run configuration action (wizard/validate/export)
echo   run.bat --hardware-check   Check hardware compatibility
echo   run.bat --help             Show this help
goto end

:error
echo Error: Missing argument for %1
echo Use 'run.bat --help' for usage information
goto end

:end
if errorlevel 1 (
    echo Error occurred. Check logs for details.
    pause
)