#!/bin/bash

# AI Trading Swarm - Enhanced Edition
# Installation Script for Unix/Linux/macOS
# ======================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="AI Trading Swarm - Enhanced Edition"
VERSION="1.0.0"
PYTHON_MIN_VERSION="3.8"
PROJECT_DIR="$(pwd)"
VENV_DIR="${PROJECT_DIR}/venv"

# Functions
print_header() {
    echo -e "${BLUE}"
    echo "╔══════════════════════════════════════════════════════════════════════════════╗"
    echo "║                                                                              ║"
    echo "║    🤖 AI TRADING SWARM - ENHANCED EDITION 🤖                                ║"
    echo "║                                                                              ║"
    echo "║    Advanced AI-Powered Cryptocurrency Trading System                        ║"
    echo "║    with Hardware-Aware Optimization & Multi-Agent Intelligence              ║"
    echo "║                                                                              ║"
    echo "║    Version: $VERSION                                                         ║"
    echo "║    Platform: $(uname -s) $(uname -m)                                        ║"
    echo "║                                                                              ║"
    echo "╚══════════════════════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

print_step() {
    echo -e "${GREEN}▶ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

check_system_requirements() {
    print_step "Checking system requirements..."
    
    # Check OS
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS="Linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macOS"
    else
        print_error "Unsupported operating system: $OSTYPE"
        exit 1
    fi
    
    # Check architecture
    ARCH=$(uname -m)
    if [[ "$ARCH" != "x86_64" && "$ARCH" != "arm64" && "$ARCH" != "aarch64" ]]; then
        print_warning "Architecture $ARCH may not be fully supported"
    fi
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python 3.8 or higher."
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
        print_success "Python $PYTHON_VERSION detected"
    else
        print_error "Python $PYTHON_VERSION is too old. Please install Python 3.8 or higher."
        exit 1
    fi
    
    # Check pip
    if ! command -v pip3 &> /dev/null; then
        print_error "pip3 is not installed. Please install pip."
        exit 1
    fi
    
    print_success "System requirements check passed"
}

check_dependencies() {
    print_step "Checking system dependencies..."
    
    local missing_deps=()
    
    # Check for required system packages
    if [[ "$OS" == "Linux" ]]; then
        # Check for build essentials
        if ! dpkg -l | grep -q build-essential && ! rpm -q gcc &> /dev/null; then
            missing_deps+=("build-essential")
        fi
        
        # Check for OpenSSL
        if ! dpkg -l | grep -q libssl-dev && ! rpm -q openssl-devel &> /dev/null; then
            missing_deps+=("libssl-dev")
        fi
        
        # Check for other common dependencies
        for pkg in "python3-dev" "python3-tk" "libffi-dev"; do
            if ! dpkg -l | grep -q "$pkg" && ! rpm -q "$pkg" &> /dev/null; then
                missing_deps+=("$pkg")
            fi
        done
    elif [[ "$OS" == "macOS" ]]; then
        # Check for Xcode command line tools
        if ! xcode-select -p &> /dev/null; then
            missing_deps+=("Xcode command line tools")
        fi
    fi
    
    if [[ ${#missing_deps[@]} -gt 0 ]]; then
        print_warning "Missing system dependencies: ${missing_deps[*]}"
        print_info "You may need to install these packages manually."
        print_info "On Ubuntu/Debian: sudo apt-get install ${missing_deps[*]}"
        print_info "On CentOS/RHEL: sudo yum install ${missing_deps[*]}"
        print_info "On macOS: xcode-select --install"
        
        read -p "Continue anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        print_success "All system dependencies are installed"
    fi
}

create_virtual_environment() {
    print_step "Creating Python virtual environment..."
    
    if [[ -d "$VENV_DIR" ]]; then
        print_warning "Virtual environment already exists"
        read -p "Remove existing environment and recreate? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$VENV_DIR"
        else
            print_info "Using existing virtual environment"
            source "$VENV_DIR/bin/activate"
            return 0
        fi
    fi
    
    python3 -m venv "$VENV_DIR"
    source "$VENV_DIR/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip
    
    print_success "Virtual environment created"
}

install_python_dependencies() {
    print_step "Installing Python dependencies..."
    
    # Install PyTorch first (platform-specific)
    print_info "Installing PyTorch..."
    
    if [[ "$OS" == "macOS" && "$ARCH" == "arm64" ]]; then
        # Apple Silicon Mac
        pip install torch torchvision torchaudio
    else
        # Other platforms (CUDA support will be detected automatically)
        pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
    fi
    
    # Install other dependencies
    print_info "Installing other dependencies..."
    pip install -r requirements.txt
    
    print_success "Python dependencies installed"
}

create_directories() {
    print_step "Creating application directories..."
    
    local dirs=("config" "data" "logs" "resources" "backups" "strategies" "models")
    
    for dir in "${dirs[@]}"; do
        mkdir -p "$PROJECT_DIR/$dir"
    done
    
    print_success "Application directories created"
}

create_default_config() {
    print_step "Creating default configuration..."
    
    # Create default config if it doesn't exist
    if [[ ! -f "config/config.json" ]]; then
        python3 -c "
from config_manager import initialize_config
from hardware_detector import HardwareDetector

detector = HardwareDetector()
profile = detector.detect_system_specs()
result = initialize_config(profile)
print('Configuration created successfully')
"
    fi
    
    print_success "Default configuration created"
}

create_startup_scripts() {
    print_step "Creating startup scripts..."
    
    # Create run script
    cat > "run.sh" << 'EOF'
#!/bin/bash
# AI Trading Swarm Startup Script

# Activate virtual environment
source venv/bin/activate

# Run the application
python3 main.py "$@"
EOF
    
    chmod +x "run.sh"
    
    # Create desktop entry (Linux)
    if [[ "$OS" == "Linux" ]]; then
        cat > "AI_Trading_Swarm.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=AI Trading Swarm
Comment=Advanced AI-powered cryptocurrency trading system
Exec=$PROJECT_DIR/run.sh
Icon=$PROJECT_DIR/resources/icon.png
Terminal=false
Categories=Office;Finance;
Keywords=trading;crypto;ai;bot;
EOF
        
        print_info "Desktop entry created: AI_Trading_Swarm.desktop"
        print_info "To install system-wide, copy to ~/.local/share/applications/"
    fi
    
    print_success "Startup scripts created"
}

install_optional_dependencies() {
    print_step "Installing optional dependencies..."
    
    # Install TA-Lib if possible
    print_info "Attempting to install TA-Lib..."
    
    if [[ "$OS" == "Linux" ]]; then
        # Try to install TA-Lib from source
        if command -v ta-lib-config &> /dev/null; then
            pip install TA-Lib
        else
            print_warning "TA-Lib not found. Some technical analysis features may be limited."
            print_info "To install TA-Lib manually:"
            print_info "  Ubuntu/Debian: sudo apt-get install ta-lib"
            print_info "  Then: pip install TA-Lib"
        fi
    elif [[ "$OS" == "macOS" ]]; then
        # Try to install TA-Lib via Homebrew
        if command -v brew &> /dev/null; then
            brew install ta-lib
            pip install TA-Lib
        else
            print_warning "Homebrew not found. TA-Lib installation skipped."
        fi
    fi
    
    print_success "Optional dependencies installed"
}

run_hardware_check() {
    print_step "Running hardware compatibility check..."
    
    python3 -c "
import asyncio
from main import hardware_check_mode
result = asyncio.run(hardware_check_mode())
exit(0 if result else 1)
"
    
    local exit_code=$?
    if [[ $exit_code -ne 0 ]]; then
        print_warning "Hardware compatibility issues detected"
        read -p "Continue installation anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    
    print_success "Hardware check completed"
}

print_installation_summary() {
    print_step "Installation Summary"
    print "=" * 50
    
    echo -e "${GREEN}"
    echo "✅ Installation completed successfully!"
    echo ""
    echo "🚀 To start AI Trading Swarm:"
    echo "   ./run.sh"
    echo ""
    echo "🔧 Configuration:"
    echo "   - Edit config/config.json for advanced settings"
    echo "   - Run with --config wizard for GUI configuration"
    echo ""
    echo "📚 Documentation:"
    echo "   - README.md: Main documentation"
    echo "   - docs/: Additional documentation"
    echo ""
    echo "🆘 Support:"
    echo "   - Check logs/ directory for troubleshooting"
    echo "   - Visit: https://github.com/enhancedtrading/ai-trading-swarm"
    echo -e "${NC}"
    
    print_info "Next steps:"
    print_info "1. Run './run.sh --config wizard' to configure the system"
    print_info "2. Set up your exchange API keys in the configuration"
    print_info "3. Configure Telegram bot for notifications (optional)"
    print_info "4. Start trading in paper mode to test the system"
    print_info "5. Switch to live mode when you're ready (USE WITH CAUTION!)"
}

main() {
    print_header
    
    # Check if running as root
    if [[ $EUID -eq 0 ]]; then
        print_error "Do not run this script as root. Please run as a normal user."
        exit 1
    fi
    
    # Welcome message
    echo -e "${BLUE}"
    echo "Welcome to the AI Trading Swarm installation script!"
    echo ""
    echo "This script will:"
    echo "• Check system requirements"
    echo "• Install Python dependencies"
    echo "• Create application directories"
    echo "• Set up configuration files"
    echo "• Create startup scripts"
    echo ""
    echo -e "${NC}"
    
    read -p "Continue with installation? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Installation cancelled."
        exit 0
    fi
    
    # Main installation steps
    check_system_requirements
    check_dependencies
    create_directories
    create_virtual_environment
    install_python_dependencies
    create_default_config
    create_startup_scripts
    install_optional_dependencies
    run_hardware_check
    
    # Final summary
    print_installation_summary
    
    # Cleanup
    deactivate 2>/dev/null || true
    
    echo ""
    print_success "🎉 AI Trading Swarm is ready to use!"
}

# Run main function
main "$@"