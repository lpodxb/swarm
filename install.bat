@echo off
REM AI Trading Swarm - Windows Installation Script
echo.
echo ========================================
echo 🤖 AI Trading Swarm - Enhanced Edition
echo Windows Installation Script
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed!
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    pause
    exit /b 1
)

echo ✅ Python found!
python --version

REM Create virtual environment
echo.
echo 📦 Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ❌ Error creating virtual environment!
    pause
    exit /b 1
)

REM Activate virtual environment
echo.
echo 🔧 Activating virtual environment...
call venv\Scripts\activate
if errorlevel 1 (
    echo ❌ Error activating virtual environment!
    pause
    exit /b 1
)

REM Upgrade pip
echo.
echo ⬆️  Upgrading pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo ⚠️  Warning: Could not upgrade pip
)

REM Install PyTorch first (for better compatibility)
echo.
echo 🧠 Installing PyTorch (this might take a while)...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
if errorlevel 1 (
    echo ⚠️  Warning: PyTorch installation had issues
    echo Trying CPU-only version...
    pip install torch torchvision torchaudio
)

REM Install other dependencies
echo.
echo 📚 Installing other dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Error installing dependencies!
    echo Check your internet connection and try again.
    pause
    exit /b 1
)

REM Create necessary directories
echo.
echo 📁 Creating directories...
if not exist "config" mkdir config
if not exist "data" mkdir data
if not exist "logs" mkdir logs
if not exist "resources" mkdir resources
if not exist "backups" mkdir backups
if not exist "strategies" mkdir strategies
if not exist "models" mkdir models

REM Initialize configuration
echo.
echo ⚙️  Initializing configuration...
python -c "from config_manager import initialize_config; from hardware_detector import HardwareDetector; detector = HardwareDetector(); profile = detector.detect_system_specs(); initialize_config(profile); print('✅ Configuration initialized successfully!')"
if errorlevel 1 (
    echo ⚠️  Warning: Could not initialize configuration
)

echo.
echo ========================================
echo 🎉 Installation Complete!
echo ========================================
echo.
echo Your AI Trading Swarm is ready to use!
echo.
echo To start the application:
echo   run.bat
echo.
echo To configure the system:
echo   run.bat --config wizard
echo.
echo To start paper trading:
echo   run.bat --mode paper
echo.
echo 📚 For more information, check README.md
echo 🤝 For help, visit: https://mxdaxfw2ngprs.ok.kimi.link
echo.
pause