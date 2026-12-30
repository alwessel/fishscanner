#!/bin/bash

# Exit on error, undefined variables, and pipe failures
set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
MIN_DISK_SPACE_KB=500000  # 500MB in KB, matches the unit of df -k
MIN_MEMORY=1000000000     # 1GB
PYTHON_VERSION="3.12"
REQUIRED_DIRS=("photos" "ocean/patterns")

# Progress tracking
total_steps=5
current_step=0

# Logging
LOG_FILE="setup.log"
exec 1> >(tee -a "$LOG_FILE")
exec 2> >(tee -a "$LOG_FILE" >&2)

# Function to show progress
show_progress() {
    current_step=$((current_step + 1))
    echo -e "${GREEN}[$current_step/$total_steps]${NC} $1"
}

# Function to show error and exit
error_exit() {
    echo -e "${RED}Error: $1${NC}"
    echo "Check $LOG_FILE for details"
    exit 1
}

# Function to show warning
show_warning() {
    echo -e "${YELLOW}Warning: $1${NC}"
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check system requirements
check_system_requirements() {
    show_progress "Checking system requirements..."
    
    # Check OS
    if [[ "$(uname)" != "Darwin" ]]; then
        error_exit "This script is only for macOS"
    fi
    
    # Check disk space
    available_space=$(df -k . | awk 'NR==2 {print $4}')
    if [ "$available_space" -lt "$MIN_DISK_SPACE_KB" ]; then
        error_exit "Not enough disk space (need at least 500MB)"
    fi
    
    # Check memory
    available_memory=$(sysctl hw.memsize | awk '{print $2}')
    if [ "$available_memory" -lt "$MIN_MEMORY" ]; then
        error_exit "Not enough memory (need at least 1GB)"
    fi
    
    # Check network connectivity
    if ! ping -c 1 github.com &> /dev/null; then
        error_exit "No internet connection"
    fi
    
    # Check required directories
    for dir in "${REQUIRED_DIRS[@]}"; do
        if [ ! -d "$dir" ]; then
            error_exit "Required directory '$dir' not found"
        fi
    done
}

# Function to check if the required Python version starts
python_installed() {
    "python${PYTHON_VERSION}" -c "import venv" >/dev/null 2>&1
}

# Function to make an installed Homebrew available that is not in the PATH
load_homebrew() {
    local brew_path
    for brew_path in /opt/homebrew/bin/brew /usr/local/bin/brew; do
        if [ -x "$brew_path" ]; then
            eval "$("$brew_path" shellenv)"
            return 0
        fi
    done
    return 1
}

# Function to install Homebrew and add it to the PATH of new terminals
install_homebrew() {
    echo "Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || error_exit "Failed to install Homebrew"
    load_homebrew || error_exit "Homebrew not found after installation"
    
    local profile="$HOME/.zprofile"
    local line="eval \"\$($(command -v brew) shellenv)\""
    if ! grep -qsF "$line" "$profile"; then
        echo "$line" >> "$profile"
        show_warning "Added Homebrew to $profile. Open a new terminal to use the brew command"
    fi
}

# Function to install Python with Homebrew if it is missing
install_python() {
    show_progress "Checking Python ${PYTHON_VERSION}..."
    
    if python_installed; then
        echo "Python ${PYTHON_VERSION} is already installed"
        return
    fi
    
    if ! command_exists brew && ! load_homebrew; then
        install_homebrew
    fi
    
    # Homebrew may update itself before each installation, which can take minutes.
    # Do that only if the installation fails with the current package list.
    local package="python@${PYTHON_VERSION}"
    echo -e "${BLUE}Installing $package...${NC}"
    if ! HOMEBREW_NO_AUTO_UPDATE=1 brew install "$package"; then
        show_warning "Installation failed, trying again after updating Homebrew"
        brew update || show_warning "Failed to update Homebrew"
        brew install "$package" || error_exit "Failed to install $package"
    fi
}

# Function to setup Python environment
setup_python() {
    show_progress "Setting up Python environment..."
    
    # Verify Python version
    if ! python_installed; then
        error_exit "Python ${PYTHON_VERSION} not found. Try running: brew link python@${PYTHON_VERSION}"
    fi
    
    local python_cmd="python${PYTHON_VERSION}"
    local version=$($python_cmd -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    if [[ "$version" != "${PYTHON_VERSION}" ]]; then
        error_exit "Wrong Python version: $version (expected ${PYTHON_VERSION})"
    fi
    
    # Remove existing venv if present
    if [ -d "venv" ]; then
        echo "Removing existing virtual environment..."
        rm -rf venv
    fi
    
    # Create and activate virtual environment
    echo "Creating virtual environment..."
    $python_cmd -m venv venv || error_exit "Failed to create virtual environment"
    
    # Activate virtual environment
    source venv/bin/activate || error_exit "Failed to activate virtual environment"
    
    # Upgrade pip
    echo "Upgrading pip..."
    pip install --upgrade pip || show_warning "Failed to upgrade pip"
    
    # Install Python dependencies
    echo "Installing Python dependencies..."
    pip install -r requirements.txt || error_exit "Failed to install Python dependencies"
}

# Function to verify installation
verify_installation() {
    show_progress "Verifying installation..."
    
    # Check if virtual environment is active
    if [[ "$VIRTUAL_ENV" != *"venv"* ]]; then
        error_exit "Virtual environment not active"
    fi
    
    # Check if all required packages are installed
    python -c "import numpy, cv2, OpenGL.GL, glfw, watchdog, pillow_heif" || error_exit "Missing required Python packages"
}

# Main installation process
main() {
    echo -e "${BLUE}🐠 Setting up FishScanner...${NC}"
    echo "Installation log will be saved to $LOG_FILE"
    
    # Clear existing log
    > "$LOG_FILE"
    
    # Run installation steps
    check_system_requirements
    install_python
    setup_python
    verify_installation
    
    # Final instructions
    show_progress "Setup complete!"
    echo -e "${GREEN}✨ FishScanner has been successfully installed!${NC}"
    echo
    echo "Run ./run.sh to start the application"
    echo
    echo "For troubleshooting, check:"
    echo "- Setup log: $LOG_FILE"
    echo "- Troubleshooting guide: TROUBLESHOOTING.md"
}

# Run main installation
main
